import ctypes
from ctypes import wintypes
import math
import struct
import sys
import threading
import time
import tkinter as tk
import winsound

# ============================================================================
# Catherine Classic (Steam) - In-Game Overlay Trainer (v1.6.0)
# Offsets estaticos extraidos directamente de Catherine.exe (32-bit)
# ============================================================================
OFF_SAVE_DATA   = 0x919A40  # Global SaveData / GameWork*
OFF_PUZZLE      = 0x952CE4  # Puzzle*
OFF_PLAYER0     = 0x95FD64  # pzlPlayer* [0] (Vincent)
OFF_PLAYER1     = 0x95FD68  # pzlPlayer* [1] (2P / Co-op)
OFF_KARMA_METER = 0x95A8A0  # Karma Meter UI*

# Offsets internos en SaveData
SAVE_BITFLAG_HI  = 0x08      # Bitflags 0x600..0x6FF
SAVE_BEST_REC    = 0x3280    # Tabla de mejores records por nivel (stride 0x74)
SAVE_BITFLAG_LO  = 0x41E8    # Bitflags 0x000..0x5FF (y >=0x700)
SAVE_KARMA_OFF   = 0x42C8    # int32 (0..255, 128=Neutral, <=95 Caos, >=164 Orden)
SAVE_DIFF_OFF    = 0x44C8    # int32 dificultad (0=Easy, 1=Normal, 2=Hard)
SAVE_DAY_OFF     = 0x44CC    # int32 dia actual (1..9)
SAVE_PILLOWS_OFF = 0x44D8    # int32 almohadas/reintentos (0..99 - NO es la puntuacion!)
SAVE_PILLOWS2    = 0x7674    # copia de almohadas en stats de nivel
SAVE_ALT_SCORE   = 0x7828    # score en modo 3 (leido por CalcStageScoreAndPrize @ 0x75F841)
SAVE_STAGE_REC   = 0x44E4    # Tabla de records de la partida actual (stride 0x74)
STAGE_REC_STRIDE = 0x74      # +0x00 prize_best, +0x02 prize_cur (3=Oro), +0x04 score, +0x08 sub_score
PUZZLE_STAGE_OFF = 0x18      # int32 stage_id actual (1..10)
PUZZLE_PANEL_OFF = 0xC0      # Puzzle->m_pPanel
PANEL_WORK_OFF   = 0x40      # PanelWork*
PANEL_MODE_OFF   = 0x2C      # int32 mode (3 = modo alternativo)
PANEL_SCORE_OFF  = 0x2EEC    # int32 SCORE REAL EN VIVO (leido por CalcStageScoreAndPrize @ 0x75F849)

SAFE_BLOCK_TYPES = (1, 2, 4)        # SOLO normal (1), pesado (2), piedra fija (4) - NUNCA pinchos(5), bomba(7), morado/oscuro(10,11)
FALLBACK_SAFE_TYPES = (1, 2, 3, 4)  # ultimo recurso: incluye agrietado (3), jamas pinchos/morados/bombas
ERROR_ALREADY_EXISTS = 183

PUZZLE_MAPMGR_OFF = 0x30     # pzlMapManager*
MAPMGR_CELLS_OFF  = 0x3C1C0  # NiTPointerList<cell*> head
MAPMGR_NPCS_OFF   = 0x3C2AC  # NiTPointerList<pzlCharacter*> head (Catherine / acompanante / ovejas)

PLAYER_MODEL_OFF  = 0x28     # NiNode wrapper
PLAYER_GRID1_OFF  = 0x6C     # int32 x, y, z (casilla de personaje)
PLAYER_GRID2_OFF  = 0x88     # int32 x, y, z (casilla de personaje)
MODEL_NIOBJ_OFF   = 0x0C     # NiAVObject*
NIOBJ_LOCAL_OFF   = 0x54     # m_kLocal.m_Translate (float x, y, z)
NIOBJ_WORLD_OFF   = 0x88     # m_kWorld.m_Translate (float x, y, z)

METER_TARGET_OFF  = 0x5C     # int32 target karma
METER_DIRTY_OFF   = 0x14     # int32 = 1 para refrescar aguja

# Flags de supervivencia y dialogos de los 5 personajes secundarios (lounge/ALIVE.BIN)
PATRON_FLAGS = [
    ("Todd",   0x0310, [0x0311, 0x0312, 0x0313, 0x0314]),
    ("Archie", 0x0320, [0x0321, 0x0322, 0x0323, 0x0324]),
    ("Daniel", 0x0330, [0x0331, 0x0332, 0x0333, 0x0334]),
    ("Morgan", 0x0340, [0x0341, 0x0342, 0x0343, 0x0344]),
    ("Justin", 0x0350, [0x0351, 0x0352, 0x0353, 0x0354]),
]

BLOCK_SIZE  = 150.0
GOLD_SCORE  = 500000  # supera todos los umbrales de Oro en Hard (incluyendo 9-5 >235k y 9-6 >300k)
KARMA_STEP  = 15
F5_COOLDOWN = 1.2
MAX_HOP_Y   = 10  # maximo de pisos por salto F5 para no romper el streaming/HUD

# Parche anti-crash en memoria para DrawSprite (exe+0x2CE7F0 -> evita crash 0x2CE831 si ecx es invalido)
OFF_DRAWSPRITE_FN   = 0x2CE7F0
OFF_DRAWSPRITE_CAVE = 0x2D2E99  # 32 bytes de padding 0xCC en .text
PAGE_EXECUTE_READWRITE     = 0x40
NORMAL_PRIORITY_CLASS      = 0x00000020
ABOVE_NORMAL_PRIORITY_CLASS = 0x00008000

# ============================================================================
# Win32 API (compatible 64-bit Python -> 32-bit Catherine.exe)
# Usa RegisterHotKey (API oficial de Windows para atajos globales)
# ============================================================================
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32   = ctypes.WinDLL("user32", use_last_error=True)

PROCESS_VM_READ           = 0x0010
PROCESS_VM_WRITE          = 0x0020
PROCESS_VM_OPERATION      = 0x0008
PROCESS_SET_INFORMATION   = 0x0200
PROCESS_QUERY_INFORMATION = 0x0400

TH32CS_SNAPPROCESS  = 0x00000002
TH32CS_SNAPMODULE   = 0x00000008
TH32CS_SNAPMODULE32 = 0x00000010

INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value

MOD_NOREPEAT = 0x4000
WM_HOTKEY    = 0x0312
WM_QUIT      = 0x0012
PM_REMOVE    = 0x0001
GWL_EXSTYLE  = -20
WS_EX_NOACTIVATE = 0x08000000
WS_EX_TOPMOST    = 0x00000008

VK_INSERT = 0x2D
VK_F5     = 0x74
VK_F6     = 0x75
VK_F7     = 0x76
VK_F8     = 0x77
VK_F9     = 0x78
VK_F10    = 0x79
VK_F11    = 0x7A

HK_F5     = 1
HK_F6     = 2
HK_F7     = 3
HK_F8     = 4
HK_F9     = 5
HK_INSERT = 6
HK_F10    = 7
HK_F11    = 8


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


class MODULEENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("th32ModuleID", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("GlblcntUsage", wintypes.DWORD),
        ("ProccntUsage", wintypes.DWORD),
        ("modBaseAddr", ctypes.POINTER(ctypes.c_byte)),
        ("modBaseSize", wintypes.DWORD),
        ("hModule", wintypes.HMODULE),
        ("szModule", wintypes.WCHAR * 256),
        ("szExePath", wintypes.WCHAR * 260),
    ]


class MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("message", wintypes.UINT),
        ("wParam", wintypes.WPARAM),
        ("lParam", wintypes.LPARAM),
        ("time", wintypes.DWORD),
        ("pt", wintypes.POINT),
    ]


kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
kernel32.CreateToolhelp32Snapshot.restype  = wintypes.HANDLE

kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32FirstW.restype  = wintypes.BOOL
kernel32.Process32NextW.argtypes  = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32NextW.restype   = wintypes.BOOL

kernel32.Module32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MODULEENTRY32W)]
kernel32.Module32FirstW.restype  = wintypes.BOOL
kernel32.Module32NextW.argtypes  = [wintypes.HANDLE, ctypes.POINTER(MODULEENTRY32W)]
kernel32.Module32NextW.restype   = wintypes.BOOL

kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.OpenProcess.restype  = wintypes.HANDLE

kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CloseHandle.restype  = wintypes.BOOL

kernel32.ReadProcessMemory.argtypes = [
    wintypes.HANDLE, wintypes.LPCVOID, wintypes.LPVOID,
    ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t),
]
kernel32.ReadProcessMemory.restype = wintypes.BOOL

kernel32.WriteProcessMemory.argtypes = [
    wintypes.HANDLE, wintypes.LPVOID, wintypes.LPCVOID,
    ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t),
]
kernel32.WriteProcessMemory.restype = wintypes.BOOL

kernel32.VirtualProtectEx.argtypes = [
    wintypes.HANDLE, wintypes.LPVOID, ctypes.c_size_t,
    wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
]
kernel32.VirtualProtectEx.restype = wintypes.BOOL

kernel32.SetProcessAffinityMask.argtypes = [wintypes.HANDLE, ctypes.c_size_t]
kernel32.SetProcessAffinityMask.restype  = wintypes.BOOL

kernel32.GetProcessAffinityMask.argtypes = [
    wintypes.HANDLE, ctypes.POINTER(ctypes.c_size_t), ctypes.POINTER(ctypes.c_size_t)
]
kernel32.GetProcessAffinityMask.restype = wintypes.BOOL

kernel32.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
kernel32.SetPriorityClass.restype  = wintypes.BOOL

kernel32.FlushInstructionCache.argtypes = [wintypes.HANDLE, wintypes.LPCVOID, ctypes.c_size_t]
kernel32.FlushInstructionCache.restype  = wintypes.BOOL

kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
kernel32.CreateMutexW.restype  = wintypes.HANDLE

user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.RegisterHotKey.restype  = wintypes.BOOL

user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.UnregisterHotKey.restype  = wintypes.BOOL

user32.PeekMessageW.argtypes = [
    ctypes.POINTER(MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT
]
user32.PeekMessageW.restype = wintypes.BOOL

user32.GetMessageW.argtypes = [
    ctypes.POINTER(MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT
]
user32.GetMessageW.restype = wintypes.BOOL

user32.PostThreadMessageW.argtypes = [
    wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
]
user32.PostThreadMessageW.restype = wintypes.BOOL

user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowLongW.restype  = ctypes.c_long

user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
user32.SetWindowLongW.restype  = ctypes.c_long

kernel32.GetCurrentThreadId.argtypes = []
kernel32.GetCurrentThreadId.restype  = wintypes.DWORD


def beep(freq=900, ms=70):
    def _play():
        try:
            winsound.Beep(freq, ms)
        except Exception:
            pass
    threading.Thread(target=_play, daemon=True).start()


class CatherineMemory:
    def __init__(self):
        self.pid = None
        self.handle = None
        self.base = None
        self.guard_ok = False
        self.affinity_ok = False
        self.anticrash_enabled = True
        self._sys_affinity_mask = 0xFF

    def close(self):
        if self.handle:
            kernel32.CloseHandle(self.handle)
        self.pid = None
        self.handle = None
        self.base = None
        self.guard_ok = False
        self.affinity_ok = False

    def attach(self, exe_name="Catherine.exe"):
        self.close()
        pid = self._find_pid(exe_name)
        if not pid:
            return False
        base = self._find_module_base(pid, exe_name)
        if not base:
            return False
        access = (
            PROCESS_VM_READ
            | PROCESS_VM_WRITE
            | PROCESS_VM_OPERATION
            | PROCESS_SET_INFORMATION
            | PROCESS_QUERY_INFORMATION
        )
        handle = kernel32.OpenProcess(access, False, pid)
        if not handle:
            return False
        self.pid = pid
        self.base = base
        self.handle = handle
        proc_m = ctypes.c_size_t(0)
        sys_m = ctypes.c_size_t(0)
        if kernel32.GetProcessAffinityMask(handle, ctypes.byref(proc_m), ctypes.byref(sys_m)):
            self._sys_affinity_mask = sys_m.value or 0xFF
        if self.anticrash_enabled:
            self.set_anticrash(True)
        return True

    def set_anticrash(self, enabled):
        self.anticrash_enabled = bool(enabled)
        if not self.handle:
            return False
        if enabled:
            self.guard_ok = self.apply_crash_guard()
            # 2 nucleos (CPU 0-1) + prioridad alta: maxima estabilidad en el port DX9 de Catherine
            mask = 0x03 if (self._sys_affinity_mask & 0x03) == 0x03 else self._sys_affinity_mask
            self.affinity_ok = bool(kernel32.SetProcessAffinityMask(self.handle, mask))
            kernel32.SetPriorityClass(self.handle, ABOVE_NORMAL_PRIORITY_CLASS)
            return self.guard_ok or self.affinity_ok
        else:
            kernel32.SetProcessAffinityMask(self.handle, self._sys_affinity_mask)
            kernel32.SetPriorityClass(self.handle, NORMAL_PRIORITY_CLASS)
            self.affinity_ok = False
            return True

    def apply_crash_guard(self):
        """Instala una comprobacion 'if (ecx < 0x10000 || ecx >= 0x70000000) return;'
        en DrawSprite (exe+0x2CE7F0) usando un hueco libre de 32 bytes en exe+0x2D2E99."""
        fn_addr = self.base + OFF_DRAWSPRITE_FN
        cave_addr = self.base + OFF_DRAWSPRITE_CAVE
        orig_head = bytes.fromhex("53 8b dc 83 ec 08")
        orig_cave = b"\xcc" * 28

        # Calcular saltos relativos exactos
        rel_to_cave = cave_addr - (fn_addr + 5)
        head_patch = b"\xe9" + struct.pack("<i", rel_to_cave) + b"\x90"

        # Si ya esta parcheado de una sesion anterior, devolver True
        cur_head = self.read_bytes(fn_addr, 6)
        if cur_head == head_patch:
            return True
        cur_cave = self.read_bytes(cave_addr, 28)
        if cur_head != orig_head or cur_cave != orig_cave:
            return False

        # Cave (28 bytes):
        #  +0  (6): 81 f9 00 00 01 00  cmp ecx, 0x00010000
        #  +6  (2): 72 13              jb  +27 (ret)
        #  +8  (6): 81 f9 00 00 00 70  cmp ecx, 0x70000000
        #  +14 (2): 73 0b              jae +27 (ret)
        #  +16 (6): 53 8b dc 83 ec 08  push ebx; mov ebx, esp; sub esp, 8
        #  +22 (5): e9 <rel_back>      jmp fn_addr + 6
        #  +27 (1): c3                 ret
        rel_back = (fn_addr + 6) - (cave_addr + 27)
        cave_patch = (
            bytes.fromhex("81 f9 00 00 01 00 72 13 81 f9 00 00 00 70 73 0b 53 8b dc 83 ec 08")
            + b"\xe9" + struct.pack("<i", rel_back)
            + b"\xc3"
        )

        old_p1 = wintypes.DWORD(0)
        old_p2 = wintypes.DWORD(0)
        if not kernel32.VirtualProtectEx(
            self.handle, ctypes.c_void_p(cave_addr), 32,
            PAGE_EXECUTE_READWRITE, ctypes.byref(old_p1)
        ):
            return False
        if not kernel32.VirtualProtectEx(
            self.handle, ctypes.c_void_p(fn_addr), 16,
            PAGE_EXECUTE_READWRITE, ctypes.byref(old_p2)
        ):
            dummy = wintypes.DWORD(0)
            kernel32.VirtualProtectEx(self.handle, ctypes.c_void_p(cave_addr), 32, old_p1.value, ctypes.byref(dummy))
            return False
        try:
            ok1 = self.write_bytes(cave_addr, cave_patch)
            ok2 = self.write_bytes(fn_addr, head_patch)
            if ok1 and ok2:
                kernel32.FlushInstructionCache(self.handle, ctypes.c_void_p(cave_addr), 32)
                kernel32.FlushInstructionCache(self.handle, ctypes.c_void_p(fn_addr), 16)
            return ok1 and ok2
        finally:
            dummy = wintypes.DWORD(0)
            kernel32.VirtualProtectEx(self.handle, ctypes.c_void_p(fn_addr), 16, old_p2.value, ctypes.byref(dummy))
            kernel32.VirtualProtectEx(self.handle, ctypes.c_void_p(cave_addr), 32, old_p1.value, ctypes.byref(dummy))

    def is_alive(self):
        if not self.handle or not self.base:
            return False
        return self.read_u32(self.base) is not None

    @staticmethod
    def _find_pid(exe_name):
        snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
        if snap == INVALID_HANDLE_VALUE:
            return None
        try:
            pe = PROCESSENTRY32W()
            pe.dwSize = ctypes.sizeof(PROCESSENTRY32W)
            if kernel32.Process32FirstW(snap, ctypes.byref(pe)):
                while True:
                    if pe.szExeFile.lower() == exe_name.lower():
                        return pe.th32ProcessID
                    if not kernel32.Process32NextW(snap, ctypes.byref(pe)):
                        break
        finally:
            kernel32.CloseHandle(snap)
        return None

    @staticmethod
    def _find_module_base(pid, module_name):
        snap = kernel32.CreateToolhelp32Snapshot(
            TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32, pid
        )
        if snap == INVALID_HANDLE_VALUE:
            return None
        try:
            me = MODULEENTRY32W()
            me.dwSize = ctypes.sizeof(MODULEENTRY32W)
            if kernel32.Module32FirstW(snap, ctypes.byref(me)):
                while True:
                    if me.szModule.lower() == module_name.lower():
                        return ctypes.cast(me.modBaseAddr, ctypes.c_void_p).value
                    if not kernel32.Module32NextW(snap, ctypes.byref(me)):
                        break
        finally:
            kernel32.CloseHandle(snap)
        return None

    @staticmethod
    def _is_valid_ptr(addr):
        return isinstance(addr, int) and 0x00010000 <= addr < 0x7FFF0000

    def read_bytes(self, addr, size):
        if not self.handle or not self._is_valid_ptr(addr) or size <= 0:
            return None
        buf = ctypes.create_string_buffer(size)
        read = ctypes.c_size_t(0)
        ok = kernel32.ReadProcessMemory(
            self.handle, ctypes.c_void_p(addr), buf, size, ctypes.byref(read)
        )
        if not ok or read.value != size:
            return None
        return buf.raw

    def write_bytes(self, addr, data):
        if not self.handle or not self._is_valid_ptr(addr) or not data:
            return False
        buf = ctypes.create_string_buffer(data, len(data))
        written = ctypes.c_size_t(0)
        ok = kernel32.WriteProcessMemory(
            self.handle, ctypes.c_void_p(addr), buf, len(data), ctypes.byref(written)
        )
        return bool(ok and written.value == len(data))

    def read_u32(self, addr):
        b = self.read_bytes(addr, 4)
        return struct.unpack("<I", b)[0] if b else None

    def read_i32(self, addr):
        b = self.read_bytes(addr, 4)
        return struct.unpack("<i", b)[0] if b else None

    def write_u32(self, addr, val):
        return self.write_bytes(addr, struct.pack("<I", val & 0xFFFFFFFF))

    def write_i32(self, addr, val):
        return self.write_bytes(addr, struct.pack("<i", val))

    # --- Bitflags del juego ---

    def _bitflag_loc(self, flag_id):
        save = self.read_u32(self.base + OFF_SAVE_DATA)
        if not save:
            return None, None
        if 0x600 <= flag_id <= 0x6FF:
            idx = (flag_id - 0x600) >> 5
            addr = save + SAVE_BITFLAG_HI + idx * 4
        else:
            idx = flag_id >> 5
            addr = save + SAVE_BITFLAG_LO + idx * 4
        bit = flag_id & 31
        return addr, bit

    def bit_chk(self, flag_id):
        addr, bit = self._bitflag_loc(flag_id)
        if addr is None:
            return None
        val = self.read_u32(addr)
        if val is None:
            return None
        return bool(val & (1 << bit))

    def bit_set(self, flag_id, on=True):
        addr, bit = self._bitflag_loc(flag_id)
        if addr is None:
            return False
        val = self.read_u32(addr)
        if val is None:
            return False
        if on:
            val |= (1 << bit)
        else:
            val &= ~(1 << bit)
        return self.write_u32(addr, val)

    def is_save_loaded(self):
        save = self.read_u32(self.base + OFF_SAVE_DATA)
        if not self._is_valid_ptr(save):
            return False
        day = self.read_i32(save + SAVE_DAY_OFF)
        diff = self.read_i32(save + SAVE_DIFF_OFF)
        return (day is not None and 1 <= day <= 10) and (diff is not None and 0 <= diff <= 2)

    def heal_corrupted_pillows(self):
        """Auto-repara almohadas corruptas (>99 o <0) de versiones anteriores."""
        if not self.is_save_loaded():
            return False
        save = self.read_u32(self.base + OFF_SAVE_DATA)
        healed = False
        for off in (SAVE_PILLOWS_OFF, SAVE_PILLOWS2):
            v = self.read_i32(save + off)
            if v is not None and (v < 0 or v > 99):
                self.write_i32(save + off, 9)
                healed = True
        return healed

    def get_patrons_status(self):
        if not self.is_save_loaded():
            return None
        alive_count = 0
        for _, death_flag, _ in PATRON_FLAGS:
            dead = self.bit_chk(death_flag)
            if not dead:
                alive_count += 1
        return alive_count, len(PATRON_FLAGS)

    def save_all_patrons(self):
        """Limpia los 5 flags de muerte (0x0310..0x0350 -> 0 = VIVOS) y marca los 20
        dialogos clave (0x0311..0x0354 -> 1) para desbloquear sus charlas finales y trofeos."""
        if not self.is_save_loaded():
            return False, "load_first"
        ok = True
        for _, death_flag, talk_flags in PATRON_FLAGS:
            ok &= self.bit_set(death_flag, False)
            for f in talk_flags:
                ok &= self.bit_set(f, True)
        if ok:
            return True, "f9_ok"
        return False, "f9_err"

    # --- Karma, Puntuacion y Teletransporte ---

    def get_karma(self):
        if not self.is_save_loaded():
            return None
        save = self.read_u32(self.base + OFF_SAVE_DATA)
        val = self.read_i32(save + SAVE_KARMA_OFF)
        if val is None or val < 0 or val > 255:
            return None
        return val

    def set_karma(self, new_val):
        if not self.is_save_loaded():
            return False
        save = self.read_u32(self.base + OFF_SAVE_DATA)
        new_val = max(0, min(255, int(new_val)))
        return self.write_i32(save + SAVE_KARMA_OFF, new_val)

    def get_current_stage_idx(self):
        """Devuelve el indice de nivel 0..9 (Stage 1..10) o None."""
        puzzle = self.read_u32(self.base + OFF_PUZZLE)
        if puzzle:
            sid = self.read_i32(puzzle + PUZZLE_STAGE_OFF)
            if sid is not None and 1 <= sid <= 10:
                return sid - 1
        save = self.read_u32(self.base + OFF_SAVE_DATA)
        if save:
            day = self.read_i32(save + SAVE_DAY_OFF)
            if day is not None and 1 <= day <= 10:
                return day - 1
        return None

    def _get_live_score_addr(self):
        """Devuelve la direccion del score real en vivo que lee CalcStageScoreAndPrize (0x75F849)."""
        puzzle = self.read_u32(self.base + OFF_PUZZLE)
        if not self._is_valid_ptr(puzzle):
            return None
        panel = self.read_u32(puzzle + PUZZLE_PANEL_OFF)
        if not self._is_valid_ptr(panel):
            return None
        work = self.read_u32(panel + PANEL_WORK_OFF)
        if not self._is_valid_ptr(work):
            return None
        mode = self.read_i32(work + PANEL_MODE_OFF)
        if mode == 3:
            save = self.read_u32(self.base + OFF_SAVE_DATA)
            return (save + SAVE_ALT_SCORE) if self._is_valid_ptr(save) else None
        return work + PANEL_SCORE_OFF

    def get_score(self):
        live_addr = self._get_live_score_addr()
        if live_addr is not None:
            v = self.read_i32(live_addr)
            if v is not None:
                return v
        save = self.read_u32(self.base + OFF_SAVE_DATA)
        if not save:
            return None
        diff = self.read_i32(save + SAVE_DIFF_OFF)
        idx = self.get_current_stage_idx()
        if diff is None or idx is None or not (0 <= diff <= 2):
            return None
        rec = save + SAVE_STAGE_REC + (diff * 10 + idx) * STAGE_REC_STRIDE
        return self.read_i32(rec + 4)

    def set_gold_score(self, score=GOLD_SCORE):
        """Escribe 500,000 en el score real en vivo ([[[Puzzle+0xC0]+0x40]+0x2EEC]) que lee
        CalcStageScoreAndPrize al tocar la meta -> Oro 100% confirmado incluso en 9-5 y 9-6 Hard,
        actualizando nativamente el logro 'The Golden Child' SIN tocar almohadas (0x44D8)."""
        ok = False
        live_addr = self._get_live_score_addr()
        if live_addr is not None:
            ok |= self.write_i32(live_addr, int(score))

        save = self.read_u32(self.base + OFF_SAVE_DATA)
        if not self._is_valid_ptr(save):
            return ok
        diff = self.read_i32(save + SAVE_DIFF_OFF)
        idx = self.get_current_stage_idx()
        if diff is None or idx is None or not (0 <= diff <= 2):
            return ok
        # Auto-reparar almohadas si alguna version anterior las dejo corruptas (>99)
        pillows = self.read_i32(save + SAVE_PILLOWS_OFF)
        if pillows is not None and (pillows < 0 or pillows > 99):
            self.write_i32(save + SAVE_PILLOWS_OFF, 9)

        slot_off = (diff * 10 + idx) * STAGE_REC_STRIDE
        rec = save + SAVE_STAGE_REC + slot_off
        best = save + SAVE_BEST_REC + slot_off
        ok &= self.write_bytes(rec + 0, b"\x03") if ok else self.write_bytes(rec + 0, b"\x03")
        self.write_bytes(rec + 2, b"\x03")
        self.write_i32(rec + 4, int(score))
        self.write_i32(rec + 8, int(score))
        self.write_bytes(best + 0, b"\x03")
        self.write_i32(best + 4, int(score))
        return True

    def get_loaded_cells(self):
        puzzle = self.read_u32(self.base + OFF_PUZZLE)
        if not puzzle:
            return None, []
        map_mgr = self.read_u32(puzzle + PUZZLE_MAPMGR_OFF)
        if not map_mgr:
            return None, []
        map_mode = self.read_i32(map_mgr + 8)
        node = self.read_u32(map_mgr + MAPMGR_CELLS_OFF)
        goal = None
        cells = []
        steps = 0
        while node and steps < 20000:
            steps += 1
            cell = self.read_u32(node + 8)
            if cell:
                ctype = self.read_i32(cell + 0x10)
                gx = self.read_i32(cell + 0x58)
                gy = self.read_i32(cell + 0x5C)
                gz = self.read_i32(cell + 0x60)
                if gx is not None and gy is not None and gz is not None:
                    cells.append((gx, gy, gz, ctype))
                    if ctype == 0x0D:
                        c1c = self.read_i32(cell + 0x1C)
                        if map_mode == 0x0B or c1c == 0:
                            goal = (gx, gy, gz)
                    elif ctype == 0x0E:
                        goal = (gx, gy, gz)
            node = self.read_u32(node)
        return goal, cells

    def get_player_ptrs(self):
        player = self.read_u32(self.base + OFF_PLAYER0)
        if not player:
            return None, None
        model = self.read_u32(player + PLAYER_MODEL_OFF)
        if not model:
            return player, None
        niobj = self.read_u32(model + MODEL_NIOBJ_OFF)
        return player, (niobj or None)

    def get_player_world_pos(self):
        _, niobj = self.get_player_ptrs()
        if not self._is_valid_ptr(niobj):
            return None
        b = self.read_bytes(niobj + NIOBJ_WORLD_OFF, 12)
        if not b:
            return None
        x, y, z = struct.unpack("<fff", b)
        if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(z)):
            return None
        if not (-10000.0 <= x <= 40000.0 and -10000.0 <= y <= 100000.0 and -10000.0 <= z <= 40000.0):
            return None
        return (x, y, z)

    def teleport_to_block(self, gx, gy, gz):
        if not (0 <= gx <= 120 and 0 <= gy <= 400 and 0 <= gz <= 120):
            return False
        player, niobj = self.get_player_ptrs()
        if not self._is_valid_ptr(player) or not self._is_valid_ptr(niobj):
            return False
        wx = float(gx) * BLOCK_SIZE
        wy = (float(gy) + 0.5) * BLOCK_SIZE
        wz = float(gz) * BLOCK_SIZE
        pos_pack = struct.pack("<fff", wx, wy, wz)
        ok1 = self.write_bytes(niobj + NIOBJ_LOCAL_OFF, pos_pack)
        ok2 = self.write_bytes(niobj + NIOBJ_WORLD_OFF, pos_pack)
        grid_pack = struct.pack("<iii", gx, gy + 1, gz)
        self.write_bytes(player + PLAYER_GRID1_OFF, grid_pack)
        self.write_bytes(player + PLAYER_GRID2_OFF, grid_pack)
        return ok1 and ok2

    def teleport_up_or_goal(self):
        if not self.is_alive():
            return False, ("tp_no_lvl", {})
        goal, cells = self.get_loaded_cells()
        valid_cells = [
            (x, y, z, t) for (x, y, z, t) in cells
            if 0 <= x <= 120 and 0 <= y <= 400 and 0 <= z <= 120
        ]
        if len(valid_cells) < 5:
            return False, ("tp_no_lvl", {})
        ppos = self.get_player_world_pos()
        if not ppos:
            return False, ("tp_not_ready", {})
        pgx = int((ppos[0] + 75.0) / BLOCK_SIZE)
        pgy = int((ppos[1] + 150.0) / BLOCK_SIZE) - 1
        pgz = int((ppos[2] + 75.0) / BLOCK_SIZE)

        if goal:
            gx, gy, gz = goal
            if (pgx, pgy, pgz) == (gx, gy, gz):
                return True, ("tp_at_goal", {})
            if self.teleport_to_block(gx, gy, gz):
                self.set_gold_score(GOLD_SCORE)
                return True, ("tp_goal_ok", {"gx": gx, "gy": gy, "gz": gz})
            return False, ("tp_goal_err", {})

        max_loaded_y = max(c[1] for c in valid_cells)
        safe_ceiling = min(max_loaded_y - 1, pgy + MAX_HOP_Y)
        occupied = {(x, y, z) for (x, y, z, _) in valid_cells}
        # SOLO bloques 100% seguros (nunca pinchos, bombas ni bloques morados/oscuros)
        candidates = [
            (y, 0 if t == 1 else 1, abs(x - pgx) + abs(z - pgz), x, z)
            for (x, y, z, t) in valid_cells
            if t in SAFE_BLOCK_TYPES and pgy < y <= safe_ceiling and (x, y + 1, z) not in occupied
        ]
        if not candidates:
            candidates = [
                (y, 0 if t == 1 else 1, abs(x - pgx) + abs(z - pgz), x, z)
                for (x, y, z, t) in valid_cells
                if t in FALLBACK_SAFE_TYPES and y > pgy and (x, y + 1, z) not in occupied
            ]
        if not candidates:
            return False, ("tp_wait_chunk", {})

        candidates.sort(key=lambda c: (-c[0], c[1], c[2]))
        gy, _, _, gx, gz = candidates[0]

        if self.teleport_to_block(gx, gy, gz):
            return True, ("tp_up_ok", {"gy": gy})
        return False, ("tp_up_err", {})

    def _get_partner_target(self):
        """Devuelve ('p1', ptr, niobj) o ('npc', ptr, niobj) para Catherine/acompanante (NUNCA el jefe)."""
        p1 = self.read_u32(self.base + OFF_PLAYER1)
        if self._is_valid_ptr(p1):
            mdl = self.read_u32(p1 + PLAYER_MODEL_OFF)
            if self._is_valid_ptr(mdl):
                ni = self.read_u32(mdl + MODEL_NIOBJ_OFF)
                if self._is_valid_ptr(ni) and self._read_valid_niobj_pos(ni) is not None:
                    return ("p1", p1, ni)
        puzzle = self.read_u32(self.base + OFF_PUZZLE)
        if not self._is_valid_ptr(puzzle):
            return None
        map_mgr = self.read_u32(puzzle + PUZZLE_MAPMGR_OFF)
        if not self._is_valid_ptr(map_mgr):
            return None
        node = self.read_u32(map_mgr + MAPMGR_NPCS_OFF)
        steps = 0
        while self._is_valid_ptr(node) and steps < 32:
            steps += 1
            npc = self.read_u32(node + 8)
            if self._is_valid_ptr(npc):
                mdl = self.read_u32(npc + PLAYER_MODEL_OFF)
                if self._is_valid_ptr(mdl):
                    ni = self.read_u32(mdl + MODEL_NIOBJ_OFF)
                    if self._is_valid_ptr(ni) and self._read_valid_niobj_pos(ni) is not None:
                        return ("npc", npc, ni)
            node = self.read_u32(node)
        return None

    def _read_valid_niobj_pos(self, niobj):
        b = self.read_bytes(niobj + NIOBJ_WORLD_OFF, 12)
        if not b:
            return None
        x, y, z = struct.unpack("<fff", b)
        if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(z)):
            return None
        if not (-10000.0 <= x <= 40000.0 and -10000.0 <= y <= 100000.0 and -10000.0 <= z <= 40000.0):
            return None
        return (x, y, z)

    def teleport_partner(self):
        """Teletransporta de forma segura a Catherine / Partner (Player1 o pzlEnemy AI)
        a la meta o a un bloque solido libre junto a Vincent (evitando solapamiento)."""
        if not self.is_alive():
            return False, ("tp_no_lvl", {})
        target = self._get_partner_target()
        if not target:
            return False, ("tp_cat_none", {})
        kind, ptr, niobj = target
        goal, cells = self.get_loaded_cells()
        valid_cells = [
            (x, y, z, t) for (x, y, z, t) in cells
            if 0 <= x <= 120 and 0 <= y <= 400 and 0 <= z <= 120
        ]
        if len(valid_cells) < 5:
            return False, ("tp_no_lvl", {})

        if goal:
            gx, gy, gz = goal
            dest_key = "tp_cat_goal"
        else:
            ppos = self.get_player_world_pos()
            if not ppos:
                return False, ("tp_not_ready", {})
            pgx = int((ppos[0] + 75.0) / BLOCK_SIZE)
            pgy = int((ppos[1] + 150.0) / BLOCK_SIZE) - 1
            pgz = int((ppos[2] + 75.0) / BLOCK_SIZE)
            occupied = {(x, y, z) for (x, y, z, _) in valid_cells}
            # Preferir un bloque solido seguro adyacente a Vincent para no solaparse
            adj = [
                (abs(y - pgy), abs(x - pgx) + abs(z - pgz), 0 if t == 1 else 1, x, y, z)
                for (x, y, z, t) in valid_cells
                if t in SAFE_BLOCK_TYPES
                and abs(y - pgy) <= 1
                and 1 <= (abs(x - pgx) + abs(z - pgz)) <= 3
                and (x, y + 1, z) not in occupied
            ]
            if adj:
                adj.sort()
                _, _, _, gx, gy, gz = adj[0]
            else:
                gx, gy, gz = pgx, pgy, pgz
            dest_key = "tp_cat_vincent"

        if not (0 <= gx <= 120 and 0 <= gy <= 400 and 0 <= gz <= 120):
            return False, ("tp_cat_err", {})

        wx = float(gx) * BLOCK_SIZE
        wy = (float(gy) + 0.5) * BLOCK_SIZE
        wz = float(gz) * BLOCK_SIZE
        pos_pack = struct.pack("<fff", wx, wy, wz)
        ok1 = self.write_bytes(niobj + NIOBJ_LOCAL_OFF, pos_pack)
        ok2 = self.write_bytes(niobj + NIOBJ_WORLD_OFF, pos_pack)
        grid_pack = struct.pack("<iii", gx, gy + 1, gz)
        self.write_bytes(ptr + PLAYER_GRID1_OFF, grid_pack)
        self.write_bytes(ptr + PLAYER_GRID2_OFF, grid_pack)
        if ok1 and ok2:
            return True, (dest_key, {"gx": gx, "gy": gy, "gz": gz})
        return False, ("tp_cat_err", {})


# ============================================================================
# Traducciones ES / EN
# ============================================================================
LANG = {
    "es": {
        "title": "★ CATHERINE MOD v1.6",
        "waiting_mini": "Esperando...",
        "waiting_status": "Estado: Esperando a Catherine.exe...",
        "connected": "Conectado",
        "connected_status": "Conectado (PID {pid}) | {guard} | {aff}",
        "closed_msg": "Catherine.exe cerrado. Esperando...",
        "attached_msg": "Conectado a Catherine.exe!",
        "init_msg": "Pulsa INSERT / F10 para desplegar o plegar",
        "karma_none": "Karma: carga una partida",
        "karma_wait": "Karma: -- / 255",
        "chaos": "CAOS",
        "order": "ORDEN",
        "neutral": "NEUTRAL",
        "goal_ready": "META LISTA",
        "floor": "Piso {y}",
        "out_of_level": "Fuera de nivel",
        "info_wait": "Nivel: --  |  Puntos: --\nSecundarios: --/5",
        "info_fmt": "Nivel: {lvl}  |  Pts: {pts}\nSecundarios a salvo: {pat}",
        "dial": "dial.",
        "btn_f5": "[F5] Teletransporte a la META (+ Oro)",
        "btn_f11": "[F11] TP Catherine / Pareja (Nivel final)",
        "btn_f6": "[F6] Premio ORO confirmado (500,000)",
        "btn_f8": "[F8] -15 Caos",
        "btn_f7": "[F7] +15 Orden",
        "btn_f9": "[F9] Mantener vivos a los secundarios (5/5)",
        "f9_ok": "Flags de muerte limpiados (5/5 secundarios vivos)!",
        "btn_ac_on": "Anti-Crash: ON  (Guard + 2-Core + Prio)",
        "btn_ac_off": "Anti-Crash: OFF  (clic para activar)",
        "ac_on_msg": "Anti-Crash activado (DrawSprite Guard + 2-Core + Prioridad Alta).",
        "ac_off_msg": "Anti-Crash desactivado (nucleos y prioridad restaurados).",
        "hint": "INSERT / F10: Plegar  •  En pantalla completa usa Sin Bordes",
        "f5_cd": "Espera 1s entre pulsaciones de F5 (anti-crash).",
        "f6_ok": "Puntuacion subida a {score} (Oro!)",
        "f6_err": "Entra en un nivel primero para cambiar los puntos.",
        "f7_ok": "Karma -> {k}/255 (mas ORDEN)",
        "f8_ok": "Karma -> {k}/255 (mas CAOS)",
        "load_first": "Carga una partida primero.",
        "f9_err": "Error al actualizar secundarios.",
        "tp_no_lvl": "No estas dentro de un nivel activo.",
        "tp_not_ready": "Vincent no esta listo todavia.",
        "tp_at_goal": "Ya estas en la casilla final!",
        "tp_goal_ok": "META alcanzada ({gx}, {gy}, {gz}) + Oro!",
        "tp_goal_err": "Error al teletransportar a la meta.",
        "tp_wait_chunk": "Espera un momento a que cargue el siguiente tramo.",
        "tp_up_ok": "Subido al piso {gy}. Espera 1s y pulsa F5!",
        "tp_up_err": "Error al subir a Vincent.",
        "tp_cat_none": "Catherine/pareja no detectada en este nivel.",
        "tp_cat_goal": "Catherine teletransportada a la META ({gx}, {gy}, {gz})!",
        "tp_cat_vincent": "Catherine teletransportada a tu posicion (piso {gy})!",
        "tp_cat_err": "Error al teletransportar a Catherine.",
        "f11_cd": "Espera 1s entre pulsaciones de F11.",
        "toggle_btn": "EN",
    },
    "en": {
        "title": "★ CATHERINE MOD v1.6",
        "waiting_mini": "Waiting...",
        "waiting_status": "Status: Waiting for Catherine.exe...",
        "connected": "Connected",
        "connected_status": "Connected (PID {pid}) | {guard} | {aff}",
        "closed_msg": "Catherine.exe closed. Waiting...",
        "attached_msg": "Attached to Catherine.exe!",
        "init_msg": "Press INSERT / F10 to expand or collapse",
        "karma_none": "Karma: load a save first",
        "karma_wait": "Karma: -- / 255",
        "chaos": "CHAOS",
        "order": "ORDER",
        "neutral": "NEUTRAL",
        "goal_ready": "GOAL READY",
        "floor": "Floor {y}",
        "out_of_level": "Not in stage",
        "info_wait": "Stage: --  |  Score: --\nPatrons saved: --/5",
        "info_fmt": "Stage: {lvl}  |  Score: {pts}\nPatrons saved: {pat}",
        "dial": "talks",
        "btn_f5": "[F5] Teleport to GOAL (+ Gold)",
        "btn_f11": "[F11] TP Catherine / Partner (Final stage)",
        "btn_f6": "[F6] Confirmed GOLD Prize (500,000)",
        "btn_f8": "[F8] -15 Chaos",
        "btn_f7": "[F7] +15 Order",
        "btn_f9": "[F9] Keep All Patrons Alive (5/5)",
        "f9_ok": "Death flags cleared (5/5 patrons alive)!",
        "btn_ac_on": "Anti-Crash: ON  (Guard + 2-Core + Prio)",
        "btn_ac_off": "Anti-Crash: OFF  (click to enable)",
        "ac_on_msg": "Anti-Crash enabled (DrawSprite Guard + 2-Core + High Priority).",
        "ac_off_msg": "Anti-Crash disabled (CPU affinity & priority restored).",
        "hint": "INSERT / F10: Collapse  •  Use Borderless Windowed in-game",
        "f5_cd": "Wait 1s between F5 presses (anti-crash guard).",
        "f6_ok": "Score set to {score} (Gold!)",
        "f6_err": "Enter a puzzle stage first to set score.",
        "f7_ok": "Karma -> {k}/255 (more ORDER)",
        "f8_ok": "Karma -> {k}/255 (more CHAOS)",
        "load_first": "Load a save file first.",
        "f9_err": "Failed to update patron flags.",
        "tp_no_lvl": "You are not inside an active puzzle stage.",
        "tp_not_ready": "Vincent is not ready yet.",
        "tp_at_goal": "Already standing on the Goal tile!",
        "tp_goal_ok": "GOAL reached ({gx}, {gy}, {gz}) + Gold!",
        "tp_goal_err": "Failed to teleport to the Goal.",
        "tp_wait_chunk": "Wait a moment for the next tower chunk to load.",
        "tp_up_ok": "Climbed to floor {gy}. Wait 1s and press F5!",
        "tp_up_err": "Failed to teleport Vincent.",
        "tp_cat_none": "Catherine/partner not detected in this stage.",
        "tp_cat_goal": "Catherine teleported to GOAL ({gx}, {gy}, {gz})!",
        "tp_cat_vincent": "Catherine teleported to your position (floor {gy})!",
        "tp_cat_err": "Failed to teleport Catherine.",
        "f11_cd": "Wait 1s between F11 presses.",
        "toggle_btn": "ES",
    },
}


# ============================================================================
# Overlay Flotante Desplegable (Tkinter, siempre encima del juego)
# ============================================================================
class CatherineOverlay:
    BG      = "#12131d"
    BG_HDR  = "#1c1f2e"
    BG_BTN  = "#24283b"
    BG_HOV  = "#323854"
    BORDER  = "#434966"
    GOLD    = "#f5c84b"
    BLUE    = "#55b4ff"
    RED     = "#f25f6b"
    GREEN   = "#5ce08a"
    TEXT    = "#e6eaf5"
    MUTED   = "#8e96b0"

    def __init__(self):
        self.mem = CatherineMemory()
        self.lang = "es"
        self.expanded = True
        self.last_f5_time = 0.0
        self.last_f11_time = 0.0
        self.last_msg = self.t("init_msg")
        self.drag_x = 0
        self.drag_y = 0

        self.root = tk.Tk()
        self.root.title("Catherine Classic Trainer v1.6.0")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.92)
        self.root.configure(bg=self.BORDER)
        self.root.geometry("+20+20")

        self.outer = tk.Frame(self.root, bg=self.BG, padx=1, pady=1)
        self.outer.pack(fill="both", expand=True, padx=1, pady=1)

        # --- Barra superior desplegable (siempre visible, arrastrable) ---
        self.header = tk.Frame(self.outer, bg=self.BG_HDR, cursor="fleur")
        self.header.pack(fill="x")

        self.lbl_title = tk.Label(
            self.header,
            text=self.t("title"),
            bg=self.BG_HDR,
            fg=self.GOLD,
            font=("Segoe UI", 9, "bold"),
            padx=8,
            pady=5,
        )
        self.lbl_title.pack(side="left")

        self.lbl_mini = tk.Label(
            self.header,
            text=self.t("waiting_mini"),
            bg=self.BG_HDR,
            fg=self.MUTED,
            font=("Consolas", 8),
            padx=4,
        )
        self.lbl_mini.pack(side="left")

        self.btn_close = tk.Label(
            self.header,
            text="✕",
            bg=self.BG_HDR,
            fg=self.MUTED,
            font=("Segoe UI", 9, "bold"),
            padx=7,
            pady=4,
            cursor="hand2",
        )
        self.btn_close.pack(side="right")
        self.btn_close.bind("<Button-1>", lambda e: self.on_close())

        self.btn_toggle = tk.Label(
            self.header,
            text="▲",
            bg=self.BG_HDR,
            fg=self.GOLD,
            font=("Segoe UI", 9, "bold"),
            padx=6,
            pady=4,
            cursor="hand2",
        )
        self.btn_toggle.pack(side="right")
        self.btn_toggle.bind("<Button-1>", lambda e: self.toggle_expand())

        self.btn_lang = tk.Label(
            self.header,
            text=self.t("toggle_btn"),
            bg=self.BG_BTN,
            fg=self.BLUE,
            font=("Segoe UI", 8, "bold"),
            padx=6,
            pady=2,
            cursor="hand2",
        )
        self.btn_lang.pack(side="right", padx=(4, 2), pady=3)
        self.btn_lang.bind("<Button-1>", lambda e: self.toggle_lang())

        for w in (self.header, self.lbl_title, self.lbl_mini):
            w.bind("<Button-1>", self._start_drag)
            w.bind("<B1-Motion>", self._on_drag)

        # --- Cuerpo desplegable ---
        self.body = tk.Frame(self.outer, bg=self.BG, padx=10, pady=8)
        self.body.pack(fill="both", expand=True)

        self.lbl_status = tk.Label(
            self.body,
            text=self.t("waiting_status"),
            bg=self.BG,
            fg=self.MUTED,
            font=("Segoe UI", 8, "bold"),
            anchor="w",
        )
        self.lbl_status.pack(fill="x", pady=(0, 6))

        # Karma visual
        self.lbl_karma = tk.Label(
            self.body,
            text=self.t("karma_wait"),
            bg=self.BG,
            fg=self.TEXT,
            font=("Consolas", 9, "bold"),
            anchor="w",
        )
        self.lbl_karma.pack(fill="x")

        self.karma_canvas = tk.Canvas(
            self.body, width=260, height=16, bg=self.BG, highlightthickness=0
        )
        self.karma_canvas.pack(fill="x", pady=(2, 6))
        self._draw_karma_bar(None)

        # Info de nivel y secundarios
        self.lbl_info = tk.Label(
            self.body,
            text=self.t("info_wait"),
            bg=self.BG,
            fg=self.MUTED,
            font=("Consolas", 8),
            justify="left",
            anchor="w",
        )
        self.lbl_info.pack(fill="x", pady=(0, 8))

        # Botones interactivos
        self.btn_f5 = self._add_btn(self.t("btn_f5"), self.GOLD, self.do_f5)
        self.btn_f11 = self._add_btn(self.t("btn_f11"), "#ff7ad9", self.do_f11)
        self.btn_f6 = self._add_btn(self.t("btn_f6"), self.GOLD, self.do_f6)

        row_k = tk.Frame(self.body, bg=self.BG)
        row_k.pack(fill="x", pady=2)
        self.btn_f8 = self._add_btn(self.t("btn_f8"), self.RED, self.do_f8, parent=row_k, side="left", padx=(0, 3))
        self.btn_f7 = self._add_btn(self.t("btn_f7"), self.BLUE, self.do_f7, parent=row_k, side="right", padx=(3, 0))

        self.btn_f9 = self._add_btn(self.t("btn_f9"), self.GREEN, self.do_f9)
        self.btn_ac = self._add_btn(self.t("btn_ac_on"), self.GREEN, self.toggle_anticrash)

        self.lbl_msg = tk.Label(
            self.body,
            text=self.last_msg,
            bg=self.BG,
            fg=self.MUTED,
            font=("Segoe UI", 8),
            wraplength=260,
            justify="left",
            anchor="w",
        )
        self.lbl_msg.pack(fill="x", pady=(6, 0))

        self.lbl_hint = tk.Label(
            self.body,
            text=self.t("hint"),
            bg=self.BG,
            fg="#646b87",
            font=("Segoe UI", 7),
            anchor="w",
        )
        self.lbl_hint.pack(fill="x", pady=(4, 0))

        # Evitar robar el foco del teclado al juego al hacer clic en el overlay
        self.root.update_idletasks()
        try:
            hwnd = user32.GetParent(self.root.winfo_id()) or self.root.winfo_id()
            ex_style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex_style | WS_EX_NOACTIVATE | WS_EX_TOPMOST)
        except Exception:
            pass

        # Hilo dedicado para RegisterHotKey (asi Tkinter no se traga los WM_HOTKEY)
        self._closing = False
        self._hk_thread_id = None
        self._hk_thread = threading.Thread(target=self._hotkey_loop, daemon=True)
        self._hk_thread.start()

        self.last_refresh = 0.0
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.after(100, self._tick)

    def _add_btn(self, text, fg, cmd, parent=None, side=None, padx=0):
        p = parent or self.body
        btn = tk.Button(
            p,
            text=text,
            command=cmd,
            bg=self.BG_BTN,
            fg=fg,
            activebackground=self.BG_HOV,
            activeforeground=fg,
            relief="flat",
            bd=0,
            font=("Segoe UI", 8, "bold"),
            padx=8,
            pady=4,
            cursor="hand2",
            takefocus=0,
        )
        if side:
            btn.pack(side=side, fill="x", expand=True, padx=padx)
        else:
            btn.pack(fill="x", pady=2)
        btn.bind("<Enter>", lambda e: btn.configure(bg=self.BG_HOV))
        btn.bind("<Leave>", lambda e: btn.configure(bg=self.BG_BTN))
        return btn

    def _start_drag(self, event):
        self.drag_x = event.x
        self.drag_y = event.y

    def _on_drag(self, event):
        x = self.root.winfo_x() + (event.x - self.drag_x)
        y = self.root.winfo_y() + (event.y - self.drag_y)
        self.root.geometry(f"+{x}+{y}")

    def t(self, key, **kw):
        return LANG[self.lang][key].format(**kw)

    def toggle_lang(self):
        self.lang = "en" if self.lang == "es" else "es"
        self.btn_lang.configure(text=self.t("toggle_btn"))
        self.lbl_title.configure(text=self.t("title"))
        self.btn_f5.configure(text=self.t("btn_f5"))
        self.btn_f11.configure(text=self.t("btn_f11"))
        self.btn_f6.configure(text=self.t("btn_f6"))
        self.btn_f7.configure(text=self.t("btn_f7"))
        self.btn_f8.configure(text=self.t("btn_f8"))
        self.btn_f9.configure(text=self.t("btn_f9"))
        self._update_ac_btn()
        self.lbl_hint.configure(text=self.t("hint"))
        self._set_msg(self.t("init_msg"))
        self._refresh_state()
        beep(850, 35)

    def toggle_expand(self):
        self.expanded = not self.expanded
        if self.expanded:
            self.body.pack(fill="both", expand=True)
            self.btn_toggle.configure(text="▲")
        else:
            self.body.pack_forget()
            self.btn_toggle.configure(text="▼")
        beep(800 if self.expanded else 600, 40)

    def _draw_karma_bar(self, karma):
        c = self.karma_canvas
        c.delete("all")
        w, h = 260, 14
        steps = 26
        seg_w = w / steps
        for i in range(steps):
            t = i / (steps - 1)
            r = int(235 * (1 - t) + 65 * t)
            g = int(75 * (1 - t) + 170 * t)
            b = int(90 * (1 - t) + 250 * t)
            c.create_rectangle(
                i * seg_w, 3, (i + 1) * seg_w + 1, h - 2,
                fill=f"#{r:02x}{g:02x}{b:02x}", outline=""
            )
        c.create_rectangle(0, 3, w - 1, h - 2, outline=self.BORDER)
        if karma is not None:
            nx = int((karma / 255.0) * (w - 6)) + 3
            c.create_rectangle(nx - 2, 0, nx + 2, h, fill="#ffffff", outline="#000000")

    def _hotkey_loop(self):
        self._hk_thread_id = kernel32.GetCurrentThreadId()
        hotkeys = [
            (HK_F5, VK_F5),
            (HK_F6, VK_F6),
            (HK_F7, VK_F7),
            (HK_F8, VK_F8),
            (HK_F9, VK_F9),
            (HK_INSERT, VK_INSERT),
            (HK_F10, VK_F10),
            (HK_F11, VK_F11),
        ]
        reg = []
        for hk_id, vk in hotkeys:
            if user32.RegisterHotKey(None, hk_id, MOD_NOREPEAT, vk):
                reg.append(hk_id)
        msg = MSG()
        try:
            while not self._closing:
                ret = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if ret <= 0:
                    break
                if msg.message == WM_HOTKEY:
                    hk = msg.wParam
                    try:
                        self.root.after(0, self._handle_hotkey, hk)
                    except Exception:
                        break
        finally:
            for hk_id in reg:
                user32.UnregisterHotKey(None, hk_id)

    def _handle_hotkey(self, hk):
        if self._closing:
            return
        if hk in (HK_INSERT, HK_F10):
            self.toggle_expand()
        elif hk == HK_F5:
            self.do_f5()
        elif hk == HK_F6:
            self.do_f6()
        elif hk == HK_F7:
            self.do_f7()
        elif hk == HK_F8:
            self.do_f8()
        elif hk == HK_F9:
            self.do_f9()
        elif hk == HK_F11:
            self.do_f11()
        self.last_refresh = 0.0

    def _set_msg(self, msg):
        self.last_msg = msg
        self.lbl_msg.configure(text=msg)

    # --- Acciones ---

    def do_f5(self):
        if not self.mem.handle:
            return
        now = time.time()
        if now - self.last_f5_time < F5_COOLDOWN:
            self._set_msg(self.t("f5_cd"))
            return
        self.last_f5_time = now
        ok, key_or_msg = self.mem.teleport_up_or_goal()
        if isinstance(key_or_msg, tuple):
            msg = self.t(key_or_msg[0], **key_or_msg[1])
        else:
            msg = key_or_msg
        self._set_msg(msg)
        beep(1200 if ok else 400, 75)

    def do_f11(self):
        if not self.mem.handle:
            return
        now = time.time()
        if now - self.last_f11_time < F5_COOLDOWN:
            self._set_msg(self.t("f11_cd"))
            return
        self.last_f11_time = now
        ok, key_or_msg = self.mem.teleport_partner()
        if isinstance(key_or_msg, tuple):
            msg = self.t(key_or_msg[0], **key_or_msg[1])
        else:
            msg = key_or_msg
        self._set_msg(msg)
        beep(1300 if ok else 400, 75)

    def do_f6(self):
        if not self.mem.handle:
            return
        if self.mem.set_gold_score(GOLD_SCORE):
            self._set_msg(self.t("f6_ok", score=GOLD_SCORE))
            beep(1000, 75)
        else:
            self._set_msg(self.t("f6_err"))
            beep(400, 75)

    def do_f7(self):
        if not self.mem.handle:
            return
        k = self.mem.get_karma()
        if k is not None:
            nk = min(255, k + KARMA_STEP)
            self.mem.set_karma(nk)
            self._set_msg(self.t("f7_ok", k=nk))
            beep(950, 55)
        else:
            self._set_msg(self.t("load_first"))
            beep(400, 75)

    def do_f8(self):
        if not self.mem.handle:
            return
        k = self.mem.get_karma()
        if k is not None:
            nk = max(0, k - KARMA_STEP)
            self.mem.set_karma(nk)
            self._set_msg(self.t("f8_ok", k=nk))
            beep(700, 55)
        else:
            self._set_msg(self.t("load_first"))
            beep(400, 75)

    def _update_ac_btn(self):
        if self.mem.anticrash_enabled:
            self.btn_ac.configure(text=self.t("btn_ac_on"), fg=self.GREEN, activeforeground=self.GREEN)
        else:
            self.btn_ac.configure(text=self.t("btn_ac_off"), fg=self.MUTED, activeforeground=self.MUTED)

    def toggle_anticrash(self):
        new_state = not self.mem.anticrash_enabled
        self.mem.set_anticrash(new_state)
        self._update_ac_btn()
        self._set_msg(self.t("ac_on_msg" if new_state else "ac_off_msg"))
        self._refresh_state()
        beep(1100 if new_state else 550, 60)

    def do_f9(self):
        if not self.mem.handle:
            return
        ok, key_or_msg = self.mem.save_all_patrons()
        msg = self.t(key_or_msg) if key_or_msg in LANG[self.lang] else key_or_msg
        self._set_msg(msg)
        beep(1400 if ok else 400, 90)

    def _refresh_state(self):
        if not self.mem.is_alive():
            if self.mem.handle:
                self.mem.close()
                self._set_msg(self.t("closed_msg"))
            if self.mem.attach("Catherine.exe"):
                self._set_msg(self.t("attached_msg"))

        if not self.mem.handle:
            self.lbl_status.configure(text=self.t("waiting_status"), fg=self.MUTED)
            self.lbl_mini.configure(text=self.t("waiting_mini"), fg=self.MUTED)
            self.lbl_karma.configure(text=self.t("karma_wait"), fg=self.MUTED)
            self._draw_karma_bar(None)
            self.lbl_info.configure(text=self.t("info_wait"))
            return

        g_txt = "Guard:OK" if self.mem.guard_ok else "Guard:OFF"
        a_txt = "2-Core" if self.mem.affinity_ok else "All-Core"
        self.lbl_status.configure(
            text=self.t("connected_status", pid=self.mem.pid, guard=g_txt, aff=a_txt),
            fg=self.GREEN,
        )
        self.mem.heal_corrupted_pillows()
        karma = self.mem.get_karma()
        if karma is not None:
            if karma <= 95:
                align, col = self.t("chaos"), self.RED
            elif karma >= 164:
                align, col = self.t("order"), self.BLUE
            else:
                align, col = self.t("neutral"), self.GOLD
            self.lbl_karma.configure(text=f"Karma: {karma}/255 ({align})", fg=col)
            self.lbl_mini.configure(text=f"K:{karma} {align}", fg=col)
            self._draw_karma_bar(karma)
        else:
            self.lbl_karma.configure(text=self.t("karma_none"), fg=self.MUTED)
            self.lbl_mini.configure(text=self.t("connected"), fg=self.GREEN)
            self._draw_karma_bar(None)

        score = self.mem.get_score()
        goal, cells = self.mem.get_loaded_cells()
        patrons = self.mem.get_patrons_status()
        if goal:
            lvl_txt = self.t("goal_ready")
        elif cells:
            lvl_txt = self.t("floor", y=max(c[1] for c in cells))
        else:
            lvl_txt = self.t("out_of_level")
        pat_txt = f"{patrons[0]}/{patrons[1]}" if patrons else "--/5"
        self.lbl_info.configure(
            text=self.t("info_fmt", lvl=lvl_txt, pts=(score if score is not None else "-"), pat=pat_txt)
        )

    def _tick(self):
        if self._closing:
            return
        try:
            now = time.time()
            if now - self.last_refresh >= 0.45:
                self._refresh_state()
                self.last_refresh = now
        except Exception:
            pass
        self.root.after(100, self._tick)

    def on_close(self):
        self._closing = True
        if self._hk_thread_id:
            user32.PostThreadMessageW(self._hk_thread_id, WM_QUIT, 0, 0)
        self.mem.close()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    # Evitar abrir dos instancias duplicadas del overlay a la vez
    _mutex = kernel32.CreateMutexW(None, False, "Local\\CatherineClassicTrainerOverlayMutex")
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        beep(500, 120)
        sys.exit(0)
    try:
        CatherineOverlay().run()
    finally:
        if _mutex:
            kernel32.CloseHandle(_mutex)
