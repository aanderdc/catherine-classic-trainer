import ctypes
from ctypes import wintypes
import os
import struct
import time
import winsound

# ============================================================================
# Catherine Classic (Steam) - Mod / Trainer sin Cheat Engine (v1.0.2)
# Offsets estaticos extraidos directamente de Catherine.exe (32-bit)
# ============================================================================
OFF_SAVE_DATA   = 0x919A40  # Global SaveData / GameWork*
OFF_PUZZLE      = 0x952CE4  # Puzzle*
OFF_PLAYER0     = 0x95FD64  # pzlPlayer* [0] (Vincent)
OFF_KARMA_METER = 0x95A8A0  # Karma Meter UI*

# Offsets internos
SAVE_KARMA_OFF   = 0x42C8    # int32 (0..255, 128=Neutral, <=95 Caos, >=164 Orden)
SAVE_SCORE_OFF   = 0x44D8    # int32 puntuacion actual del nivel
PUZZLE_SCORE_OFF = 0x1F8     # int32 puntuacion en Puzzle
PLAYER_SCORE_OFF = 0xE4      # int32 puntuacion en Player[0]

PUZZLE_MAPMGR_OFF = 0x30     # pzlMapManager*
MAPMGR_CELLS_OFF  = 0x3C1C0  # NiTPointerList<cell*> head

PLAYER_MODEL_OFF  = 0x28     # NiNode wrapper
PLAYER_GRID1_OFF  = 0x6C     # int32 x, y, z (casilla de Vincent)
PLAYER_GRID2_OFF  = 0x88     # int32 x, y, z (casilla de Vincent)
MODEL_NIOBJ_OFF   = 0x0C     # NiAVObject*
NIOBJ_LOCAL_OFF   = 0x54     # m_kLocal.m_Translate (float x, y, z)
NIOBJ_WORLD_OFF   = 0x88     # m_kWorld.m_Translate (float x, y, z)

METER_TARGET_OFF  = 0x5C     # int32 target karma
METER_DIRTY_OFF   = 0x14     # int32 = 1 para refrescar aguja

BLOCK_SIZE  = 150.0
GOLD_SCORE  = 500000
KARMA_STEP  = 15
F5_COOLDOWN = 1.2  # segundos minimos entre saltos F5 para evitar crasheos al cargar tramos

# ============================================================================
# Win32 API (compatible 64-bit Python -> 32-bit Catherine.exe)
# Usa RegisterHotKey (API oficial de Windows para atajos globales)
# ============================================================================
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32   = ctypes.WinDLL("user32", use_last_error=True)

PROCESS_VM_READ           = 0x0010
PROCESS_VM_WRITE          = 0x0020
PROCESS_VM_OPERATION      = 0x0008
PROCESS_QUERY_INFORMATION = 0x0400

TH32CS_SNAPPROCESS  = 0x00000002
TH32CS_SNAPMODULE   = 0x00000008
TH32CS_SNAPMODULE32 = 0x00000010

INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value

MOD_NOREPEAT = 0x4000
WM_HOTKEY    = 0x0312
PM_REMOVE    = 0x0001

VK_F5 = 0x74
VK_F6 = 0x75
VK_F7 = 0x76
VK_F8 = 0x77

HOTKEY_F5 = 1
HOTKEY_F6 = 2
HOTKEY_F7 = 3
HOTKEY_F8 = 4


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

user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.RegisterHotKey.restype  = wintypes.BOOL

user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.UnregisterHotKey.restype  = wintypes.BOOL

user32.PeekMessageW.argtypes = [
    ctypes.POINTER(MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT
]
user32.PeekMessageW.restype = wintypes.BOOL


def beep(freq=900, ms=80):
    try:
        winsound.Beep(freq, ms)
    except Exception:
        pass


class CatherineMemory:
    def __init__(self):
        self.pid = None
        self.handle = None
        self.base = None

    def close(self):
        if self.handle:
            kernel32.CloseHandle(self.handle)
        self.pid = None
        self.handle = None
        self.base = None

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
            | PROCESS_QUERY_INFORMATION
        )
        handle = kernel32.OpenProcess(access, False, pid)
        if not handle:
            return False
        self.pid = pid
        self.base = base
        self.handle = handle
        return True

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

    def read_bytes(self, addr, size):
        if not self.handle or not addr or addr < 0x10000:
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
        if not self.handle or not addr or addr < 0x10000:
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

    def write_i32(self, addr, val):
        return self.write_bytes(addr, struct.pack("<i", val))

    # --- Funciones del juego ---

    def get_karma(self):
        save = self.read_u32(self.base + OFF_SAVE_DATA)
        if not save:
            return None
        val = self.read_i32(save + SAVE_KARMA_OFF)
        if val is None or val < 0 or val > 255:
            return None
        return val

    def set_karma(self, new_val):
        save = self.read_u32(self.base + OFF_SAVE_DATA)
        if not save:
            return False
        new_val = max(0, min(255, int(new_val)))
        ok = self.write_i32(save + SAVE_KARMA_OFF, new_val)
        meter = self.read_u32(self.base + OFF_KARMA_METER)
        if meter:
            self.write_i32(meter + METER_TARGET_OFF, new_val)
            self.write_i32(meter + METER_DIRTY_OFF, 1)
        return ok

    def get_score(self):
        save = self.read_u32(self.base + OFF_SAVE_DATA)
        if not save:
            return None
        return self.read_i32(save + SAVE_SCORE_OFF)

    def set_gold_score(self, score=GOLD_SCORE):
        wrote_any = False
        save = self.read_u32(self.base + OFF_SAVE_DATA)
        if save:
            wrote_any |= self.write_i32(save + SAVE_SCORE_OFF, score)
        player = self.read_u32(self.base + OFF_PLAYER0)
        if player:
            wrote_any |= self.write_i32(player + PLAYER_SCORE_OFF, score)
        puzzle = self.read_u32(self.base + OFF_PUZZLE)
        if puzzle:
            wrote_any |= self.write_i32(puzzle + PUZZLE_SCORE_OFF, score)
        return wrote_any

    def get_loaded_cells(self):
        """Devuelve (goal_pos, cells_list) donde cells_list = [(gx, gy, gz, type)]."""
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
        if not niobj:
            return None
        b = self.read_bytes(niobj + NIOBJ_WORLD_OFF, 12)
        if not b:
            return None
        return struct.unpack("<fff", b)

    def teleport_to_block(self, gx, gy, gz):
        player, niobj = self.get_player_ptrs()
        if not player or not niobj:
            return False
        # La superficie superior del bloque gy esta en (gy + 0.5) * 150.0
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
        goal, cells = self.get_loaded_cells()
        if not cells:
            return False, "No estas dentro de un nivel de torre."
        if goal:
            gx, gy, gz = goal
            # Evitar re-teletransportar si Vincent ya esta encima de la meta (durante la animacion de victoria)
            ppos = self.get_player_world_pos()
            if ppos:
                pgx = int((ppos[0] + 75.0) / BLOCK_SIZE)
                pgy = int((ppos[1] + 150.0) / BLOCK_SIZE) - 1
                pgz = int((ppos[2] + 75.0) / BLOCK_SIZE)
                if (pgx, pgy, pgz) == (gx, gy, gz):
                    return True, "Ya estas en la casilla final!"
            if self.teleport_to_block(gx, gy, gz):
                self.set_gold_score(GOLD_SCORE)
                return True, f"META alcanzada ({gx}, {gy}, {gz}) + Oro activado!"
            return False, "Error al teletransportar a la meta."

        occupied = {(x, y, z) for (x, y, z, _) in cells}
        candidates = [
            (y, 0 if t == 1 else 1, x, z)
            for (x, y, z, t) in cells
            if (x, y + 1, z) not in occupied
        ]
        if not candidates:
            top = max(cells, key=lambda c: c[1])
            gx, gy, gz = top[0], top[1], top[2]
        else:
            candidates.sort(key=lambda c: (-c[0], c[1]))
            gy, _, gx, gz = candidates[0]

        if self.teleport_to_block(gx, gy, gz):
            return True, f"Subido a lo mas alto cargado (piso {gy}). Pulsa F5 otra vez cuando cargue el siguiente tramo!"
        return False, "Error al subir a Vincent."


def format_karma_bar(karma):
    if karma is None:
        return "  [ No disponible - carga una partida ]"
    if karma <= 95:
        estado = "CAOS (Rojo)"
    elif karma >= 164:
        estado = "ORDEN (Azul)"
    else:
        estado = "NEUTRAL"
    width = 30
    pos = int(round((karma / 255.0) * width))
    pos = max(0, min(width, pos))
    bar = "-" * pos + "|" + "-" * (width - pos)
    return f"  CAOS [{bar}] ORDEN\n  Valor: {karma}/255  |  Alineacion: {estado}"


def render_ui(mem, last_msg):
    os.system("cls")
    print("=" * 64)
    print("       CATHERINE CLASSIC - MOD / TRAINER v1.0.2 (SIN CE)")
    print("=" * 64)
    if not mem.handle:
        print("\n  Estado: Esperando a que abras Catherine Classic...")
        print("  (Abre el juego desde Steam; se conectara solo)\n")
    else:
        print(f"\n  Estado: CONECTADO a Catherine.exe (PID {mem.pid})")
        print("-" * 64)
        karma = mem.get_karma()
        print("  KARMA ACTUAL:")
        print(format_karma_bar(karma))
        print("-" * 64)
        score = mem.get_score()
        goal, cells = mem.get_loaded_cells()
        ppos = mem.get_player_world_pos()
        print(f"  Puntuacion del nivel : {score if score is not None else '-'}")
        if cells:
            max_y = max(c[1] for c in cells)
            if goal:
                print(f"  Nivel detectado      : SI | META LISTA en ({goal[0]}, {goal[1]}, {goal[2]})")
            else:
                print(f"  Nivel detectado      : SI | Piso mas alto cargado: {max_y} (meta mas arriba)")
        else:
            print("  Nivel detectado      : NO (en menu / bar / cinematica)")
        if ppos:
            print(f"  Posicion de Vincent  : X={ppos[0]:.0f}, Y={ppos[1]:.0f}, Z={ppos[2]:.0f}")
        print("-" * 64)
    print("  TECLAS RAPIDAS (funcionan SIN pausar, oiras un pitido):")
    print("    [F5]  Subir a la cima / Teletransporte a la META (+ Oro)")
    print("    [F6]  Puntuacion maxima (500000 -> Oro asegurado)")
    print(f"    [F7]  Karma +{KARMA_STEP} hacia ORDEN (Azul)")
    print(f"    [F8]  Karma -{KARMA_STEP} hacia CAOS (Rojo)")
    print("    [Ctrl+C] Salir")
    print("=" * 64)
    if last_msg:
        print(f"  Ultimo evento: {last_msg}")


def register_hotkeys():
    hotkeys = [
        (HOTKEY_F5, VK_F5),
        (HOTKEY_F6, VK_F6),
        (HOTKEY_F7, VK_F7),
        (HOTKEY_F8, VK_F8),
    ]
    registered = []
    for hk_id, vk in hotkeys:
        if user32.RegisterHotKey(None, hk_id, MOD_NOREPEAT, vk):
            registered.append(hk_id)
    return registered


def unregister_hotkeys(registered):
    for hk_id in registered:
        user32.UnregisterHotKey(None, hk_id)


def main():
    mem = CatherineMemory()
    last_msg = "Listo. No hace falta pausar el juego para usar F5-F8."
    last_draw = 0.0
    last_f5_time = 0.0
    registered = register_hotkeys()
    msg = MSG()

    try:
        while True:
            if not mem.is_alive():
                if mem.handle:
                    mem.close()
                    last_msg = "Catherine.exe se cerro. Esperando..."
                if mem.attach("Catherine.exe"):
                    last_msg = "Conectado a Catherine.exe!"
                    last_draw = 0.0

            while user32.PeekMessageW(ctypes.byref(msg), None, WM_HOTKEY, WM_HOTKEY, PM_REMOVE):
                if not mem.handle:
                    continue
                hk_id = msg.wParam
                if hk_id == HOTKEY_F5:
                    now_f5 = time.time()
                    if now_f5 - last_f5_time < F5_COOLDOWN:
                        last_msg = "Espera 1 segundo entre pulsaciones de F5 (proteccion anti-crash)."
                    else:
                        last_f5_time = now_f5
                        ok, last_msg = mem.teleport_up_or_goal()
                        beep(1200 if ok else 400, 80)
                elif hk_id == HOTKEY_F6:
                    if mem.set_gold_score(GOLD_SCORE):
                        last_msg = f"Puntuacion subida a {GOLD_SCORE} (Oro!)"
                        beep(1000, 80)
                    else:
                        last_msg = "No se pudo cambiar la puntuacion."
                        beep(400, 80)
                elif hk_id == HOTKEY_F7:
                    k = mem.get_karma()
                    if k is not None:
                        nk = min(255, k + KARMA_STEP)
                        mem.set_karma(nk)
                        last_msg = f"Karma -> {nk}/255 (mas ORDEN)"
                        beep(900, 60)
                    else:
                        last_msg = "Carga una partida primero para cambiar el Karma."
                        beep(400, 80)
                elif hk_id == HOTKEY_F8:
                    k = mem.get_karma()
                    if k is not None:
                        nk = max(0, k - KARMA_STEP)
                        mem.set_karma(nk)
                        last_msg = f"Karma -> {nk}/255 (mas CAOS)"
                        beep(700, 60)
                    else:
                        last_msg = "Carga una partida primero para cambiar el Karma."
                        beep(400, 80)
                last_draw = 0.0

            now = time.time()
            if now - last_draw >= 0.5:
                render_ui(mem, last_msg)
                last_draw = now

            time.sleep(0.05)
    except KeyboardInterrupt:
        print("\nCerrando trainer...")
    finally:
        unregister_hotkeys(registered)
        mem.close()


if __name__ == "__main__":
    main()
