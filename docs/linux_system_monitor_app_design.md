## Technical Design Document: Linux Desktop System Monitor

### Document Control
- **Author:** [Your Name]
- **Version:** 1.0
- **Date:** June 15, 2025
- **Status:** Draft

---

### Table of Contents
1. Introduction
2. System Context
3. Module Decomposition
4. Detailed Component Design
   - 4.1 GUI Components
   - 4.2 Service Interfaces & APIs
   - 4.3 Data Models & Persistence Layer
   - 4.4 Plugin Framework
5. Data Flow & Sequence Diagrams
6. Configuration & Extension Points
7. Error Handling & Logging Strategy
8. Security & Access Control
9. Performance & Scalability Considerations
10. Deployment Architecture
11. Testing & Validation
12. Appendix: Class Diagrams, API Specs, Config Schemas

---

### 1. Introduction
This Technical Design Document provides low-level specifications for each component, interface contracts, data models, and operational workflows required to implement the Linux Desktop System Monitor.

### 2. System Context
The application runs on Linux desktops with GTK4 support. It interacts with local system APIs (psutil, pyudev, lm-sensors), filesystem (GIO), SQLite DB, and D-Bus for power and device management. No network services are consumed except plugin update checks (future).

#### 2.1 External Dependencies
- **psutil**: process, CPU, memory, disk, network stats
- **pyudev**: device enumeration
- **lm-sensors**: hardware sensor readings
- **GLib/GIO**: file operations and async I/O
- **SQLAlchemy + SQLite**: notes persistence
- **notify2 / GNotification**: desktop notifications
- **pluggy**: plugin management

### 3. Module Decomposition
| Module                | Responsibility                                           |
|-----------------------|-----------------------------------------------------------|
| GUI                   | Render views, capture user events, apply themes           |
| DiskService           | Fetch disk partitions & usage                             |
| ProcessService        | List and manage processes                                 |
| NetworkService        | Gather per-interface network I/O stats                    |
| SensorService         | Read CPU/GPU temps, fan speeds                            |
| PowerService          | Query battery status, switch power profiles via D-Bus     |
| AlertService          | Monitor thresholds, emit notifications                    |
| NotesService          | CRUD operations for notes database                        |
| FileExplorerService   | Directory traversal, file metadata, previews              |
| DeviceManagerService  | Enumerate hardware, driver info via pyudev & D-Bus        |
| QuickActionService    | Manage user-defined shell commands                        |
| StartupService        | Read/write autostart entries                              |
| PluginManager         | Discover, load, and invoke plugin hooks                   |
| ConfigManager         | Read/write JSON config, default settings                  |
| Logging               | Centralized logger, log rotation, log levels              |

### 4. Detailed Component Design
#### 4.1 GUI Components
- **BaseWindow**: initializes GTK Application, loads CSS, menus.
- **Sidebar**: dynamic menu built from `PluginManager.get_views()` + static entries.
- **View Classes**: each implements `IView` interface `{init_ui(), bind_model(), refresh()}`.
  - `HomeView`, `DiskView`, `ProcessView`, `NetworkView`, `SensorView`, `PowerView`, `AlertView`, `NotesView`, `ExplorerView`, `DeviceView`, `PluginView`.
- **Event Bus**: signals user actions to controllers via PyGObject signals.

#### 4.2 Service Interfaces & APIs
Each service implements a standardized interface and exposes synchronous and asynchronous methods where needed.

```python
class IProcessService:
    def list_processes(self) -> List[ProcessInfo]: ...
    def kill_process(self, pid: int) -> bool: ...

class INetworkService:
    def get_interfaces(self) -> Dict[str, NetworkInfo]: ...
    def subscribe(self, callback: Callable[[NetworkInfo], None]) -> Subscription: ...
```
- **Asynchronous Patterns**: long-running tasks (e.g., directory scan) run in `GLib.idle_add` or Python threads with `GObject.idle_add` to update UI safely.

#### 4.3 Data Models & Persistence Layer
- **ORM Entities** (SQLAlchemy):
  - `Note(id, title, content, is_todo, created_at, updated_at)`
- **Config Schema** (JSON Schema):
  - `alert_thresholds: {cpu: int, mem: int, temp: int}`,
  - `quick_actions: [{name: str, command: str}]`,
  - `theme: str`, …
- **In-Memory Caches**: recent stats stored in LRU cache (max size configurable).

#### 4.4 Plugin Framework
- **Discovery Path**: `~/.local/share/sysmon/plugins` and `/usr/lib/sysmon/plugins`.
- **Hook Specification** (via `pluggy`):
  - `hook_get_views()` → list of `(view_id, view_factory)`
  - `hook_before_refresh(module_name)`
  - `hook_after_refresh(module_name, data)`
- **Isolation**: each plugin loaded in its own namespace; exceptions caught and logged.

### 5. Data Flow & Sequence Diagrams
- **Process Termination**:
  1. User clicks kill → `ProcessView` emits `kill-request(pid)`
  2. Controller calls `ProcessService.kill_process(pid)`
  3. Service returns status → Controller triggers `ProcessService.list_processes()`
  4. `ProcessView.refresh()` updates table
- **Note Creation**:
  1. `NotesView` emits `new-note(title, content)`
  2. Controller invokes `NotesService.create(title, content)`
  3. DB commit → Service emits `note-created(note_id)`
  4. `NotesView` reloads list

*(Full UML Sequence diagrams in Appendix)*

### 6. Configuration & Extension Points
- **ConfigManager** reads `config.json`; provides API: `get(key)`, `set(key, value)`, `save()`.
- **Environment Variables** override config: `SYSMON_LOG_LEVEL`, `SYSMON_DB_PATH`.
- **Plugin API** documented in `plugins/API.md` with code samples.

### 7. Error Handling & Logging Strategy
- **Logger**: `logging` module configured at app start, writes rotating logs to `~/.cache/sysmon/logs/`.
- **Error Categories**:
  - _Transient_: retry logic (e.g., D-Bus calls)
  - _Fatal_: display user-friendly error dialog and disable module
- **User Feedback**: errors in views display via `GNotification` or inline banners.

### 8. Security & Access Control
- **File Permissions**: config and DB files created with `0o600` permissions.
- **Command Execution**: `QuickActionService` sanitizes input; no shell injection via `shlex.split`.
- **Plugin Safety**: plugins run with restricted API; no network or shell unless explicit.

### 9. Performance & Scalability Considerations
- **Refresh Intervals**: configurable per module (default 2 s for processes, 1 s for network).
- **Batching**: network and sensor readings batched to reduce syscalls.
- **Memory Footprint**: services share data buffers; cleanup caches older than 5 min.

### 10. Deployment Architecture
- **Packaging**:
  - Flatpak: manifest with sandboxed access to sensors, devices, notifications
  - AppImage: bundled Python runtime via `linuxdeploy`
- **CI/CD**: GitHub Actions pipeline:
  - Lint (`flake8`), tests (`pytest`), package builds
  - Releases triggered on GitHub tags

### 11. Testing & Validation
- **Unit Tests**: `pytest` fixtures mock system APIs; coverage reports.
- **Integration Tests**: use `pytest-gtk` for UI component loading in CI headless.
- **Manual QA Checklist**: cross-distro smoke tests, accessibility (keyboard nav).

### 12. Appendix: Class Diagrams, API Specs, Config Schemas
- **Class Diagram**: UML showing service & view classes and relationships.
- **REST-like API Specs**: for future remote extensions (gRPC interface defined).
- **JSON Schema**: full schema for `config.json`.

---

*End of Technical Design Document*

