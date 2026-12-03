const vi = {
  product: "5G Energy", scenario: "Indoor Hotspot", viewer: "Viewer 3D", phase: "PHASE 1",
  mock: "DỮ LIỆU GIẢ", replay: "Replay", openReplay: "Mở replay", replayFile: "Tệp JSON replay",
  invalidReplay: "Tệp replay sai định dạng hoặc không đọc được.", fromFile: "Snapshot từ tệp",
  baseline: "Đối chứng", agent: "Chính sách giả", scenarioPreset: "Kịch bản giả",
  train: "Train", test1: "Test1", seed: "Seed", single: "Một cảnh", split: "Chia đôi",
  layout: "Bố cục", backToMock: "Về dữ liệu giả", saving: "Tiết kiệm năng lượng",
  language: "Ngôn ngữ", brightness: "Giao diện", light: "Sáng", dark: "Tối",
  vi: "VI", en: "EN",
  speed: "Tốc độ phát", play: "Phát", pause: "Tạm dừng", rewind: "Về đầu episode",
  cursor: "Thời điểm phát", playback: "Điều khiển phát", quality: "Chất lượng",
  low: "Thấp", medium: "Vừa", high: "Cao", bloom: "Bloom", bloomHigh: "Bloom dùng mức Cao",
  layers: "Lớp hiển thị", links: "Đường nối", coverage: "Vùng phủ", shell: "Vỏ nhà ga",
  labels: "Hiện nhãn", camera: "Camera", overview: "Toàn cảnh", cellFocus: "Đến cell",
  ueFocus: "Theo UE", focus: "Đưa camera tới đây",
  cameraHint: "Kéo để xoay · Cuộn để zoom · Chuột phải để pan",
  noWebgl: "Không khởi tạo được WebGL. Hãy bật tăng tốc phần cứng để xem cảnh 3D.",
  cell: "Cell", ue: "UE", power: "Công suất", energy: "Năng lượng", ho: "Handover",
  drop: "Drop", on: "On", waking: "Waking", sleep: "Sleep", connected: "Đã kết nối",
  disconnected: "Chưa kết nối", rlf: "RLF", legend: "Chú giải trạng thái", fps: "FPS",
  snapshot: "Thời gian snapshot", details: "Chi tiết snapshot", close: "Đóng",
  coordinates: "Vị trí XYZ", mode: "Chế độ", tx: "Công suất phát", utilization: "Sử dụng PRB",
  serving: "Serving", dropped: "Đang drop", flash: "Cờ handover", yes: "Có", no: "Không",
  unitSeconds: "s", unitMeters: "m", unitPower: "W", unitEnergy: "Wh", unitTx: "dBm", bs: "BS",
};

const en: Record<keyof typeof vi, string> = {
  product: "5G Energy", scenario: "Indoor Hotspot", viewer: "3D Viewer", phase: "PHASE 1",
  mock: "MOCK DATA", replay: "Replay", openReplay: "Open replay", replayFile: "Replay JSON file",
  invalidReplay: "Invalid or unreadable replay file.", fromFile: "Snapshot from file",
  baseline: "Baseline", agent: "Mock policy", scenarioPreset: "Mock scenario",
  train: "Train", test1: "Test1", seed: "Seed", single: "Single view", split: "Split view",
  layout: "Layout", backToMock: "Back to mock", saving: "Energy savings",
  language: "Language", brightness: "Appearance", light: "Light", dark: "Dark",
  vi: "VI", en: "EN",
  speed: "Playback speed", play: "Play", pause: "Pause", rewind: "Back to episode start",
  cursor: "Playback time", playback: "Playback controls", quality: "Quality",
  low: "Low", medium: "Medium", high: "High", bloom: "Bloom", bloomHigh: "Bloom requires High quality",
  layers: "Display layers", links: "Links", coverage: "Coverage", shell: "Station shell",
  labels: "Show labels", camera: "Camera", overview: "Overview", cellFocus: "Focus cell",
  ueFocus: "Follow UE", focus: "Focus camera here",
  cameraHint: "Drag to orbit · Scroll to zoom · Right-drag to pan",
  noWebgl: "WebGL could not start. Enable hardware acceleration to view the 3D scene.",
  cell: "Cell", ue: "UE", power: "Power", energy: "Energy", ho: "Handover",
  drop: "Drop", on: "On", waking: "Waking", sleep: "Sleep", connected: "Connected",
  disconnected: "Disconnected", rlf: "RLF", legend: "Status legend", fps: "FPS",
  snapshot: "Snapshot time", details: "Snapshot details", close: "Close",
  coordinates: "XYZ position", mode: "Mode", tx: "Transmit power", utilization: "PRB usage",
  serving: "Serving", dropped: "Dropped", flash: "Handover flag", yes: "Yes", no: "No",
  unitSeconds: "s", unitMeters: "m", unitPower: "W", unitEnergy: "Wh", unitTx: "dBm", bs: "BS",
};

export const messages = { vi, en };
export type Language = keyof typeof messages;
export type Messages = typeof vi;

export function cellName(id: number, t: Messages) {
  return `${t.bs} ${String(id).padStart(2, "0")}`;
}
