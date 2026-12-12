import os
import streamlit.components.v1 as components

COMPONENT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_studio_component")
os.makedirs(COMPONENT_DIR, exist_ok=True)

HTML_CONTENT = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }
  body { margin: 0; padding: 12px; background: #f8fafc; color: #0f172a; }
  .studio-header {
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
    gap: 10px; background: #ffffff; padding: 12px 16px; border-radius: 12px;
    border: 1px solid #e2e8f0; box-shadow: 0 1px 3px rgba(0,0,0,0.04); margin-bottom: 12px;
  }
  .option-tabs { display: flex; gap: 6px; flex-wrap: wrap; }
  .tab-btn {
    padding: 8px 14px; border-radius: 8px; border: 1px solid #cbd5e1; background: #f1f5f9;
    color: #334155; font-weight: 600; font-size: 13px; cursor: pointer; transition: all 0.15s;
  }
  .tab-btn:hover { background: #e2e8f0; }
  .tab-btn.active {
    background: #2563eb; color: #ffffff; border-color: #2563eb;
    box-shadow: 0 2px 6px rgba(37, 99, 235, 0.25);
  }
  .toolbar { display: flex; gap: 8px; align-items: center; }
  .btn {
    padding: 8px 12px; border-radius: 8px; border: 1px solid #cbd5e1; background: #fff;
    font-size: 13px; font-weight: 600; cursor: pointer; display: inline-flex; align-items: center; gap: 6px;
  }
  .btn-primary { background: #10b981; color: #fff; border-color: #10b981; }
  .btn-primary:hover { background: #059669; }
  .btn-confirm { background: #ef4444; color: #fff; border-color: #ef4444; }
  .btn-confirm:hover { background: #dc2626; }

  .workspace { display: grid; grid-template-columns: 1fr 300px; gap: 16px; align-items: start; }
  @media (max-width: 820px) { .workspace { grid-template-columns: 1fr; } }

  .canvas-card {
    position: relative; background: #ffffff; border-radius: 12px; padding: 16px;
    border: 1px solid #e2e8f0; display: flex; flex-direction: column; align-items: center;
  }
  .metrics-bar {
    width: 100%; display: flex; justify-content: space-around; padding: 8px 12px;
    background: #f1f5f9; border-radius: 8px; margin-bottom: 12px; font-size: 13px; font-weight: 600;
  }
  .metric-ok { color: #059669; }
  .metric-warn { color: #dc2626; }

  canvas {
    border: 3px solid #1e293b; border-radius: 4px; background: #ffffff;
    cursor: grab; touch-action: none; box-shadow: 0 4px 12px rgba(15, 23, 42, 0.08);
  }
  canvas:active { cursor: grabbing; }

  .inspector-card {
    background: #ffffff; border-radius: 12px; padding: 16px; border: 1px solid #e2e8f0;
    box-shadow: 0 2px 8px rgba(0,0,0,0.04);
  }
  .inspector-title { font-size: 15px; font-weight: 700; margin: 0 0 12px 0; color: #1e293b; }
  .field-group { margin-bottom: 10px; }
  .field-group label { display: block; font-size: 12px; font-weight: 600; color: #64748b; margin-bottom: 4px; }
  .field-group input, .field-group select {
    width: 100%; padding: 7px 10px; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 13px;
  }
  .row-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
  .action-row { display: flex; gap: 8px; margin-top: 12px; }
  .btn-danger { background: #fee2e2; color: #b91c1c; border-color: #fecaca; width: 100%; justify-content: center; }
  .btn-rotate { background: #eff6ff; color: #1d4ed8; border-color: #bfdbfe; width: 100%; justify-content: center; }
  .hint { font-size: 12px; color: #64748b; margin-top: 10px; line-height: 1.4; }
</style>
</head>
<body>
  <div class="studio-header">
    <div class="option-tabs" id="optionTabs"></div>
    <div class="toolbar">
      <button class="btn btn-primary" onclick="addNewObject()">+ Thêm đồ vật</button>
      <button class="btn btn-confirm" onclick="syncToStreamlit(true)">✔ Chốt phương án này</button>
    </div>
  </div>

  <div class="workspace">
    <div class="canvas-card">
      <div class="metrics-bar">
        <span id="metricOverlap">Chồng lấn: 0.0%</span>
        <span id="metricWalkway">Sàn trống: 100%</span>
        <span id="metricCount">Số vật thể: 0</span>
      </div>
      <canvas id="roomCanvas" width="460" height="460"></canvas>
      <div class="hint">
        💡 <b>Thao tác:</b> Kéo khối để di chuyển • Kéo góc vuông xanh dưới-phải để đổi kích thước • Click vào vật thể để xem/sửa chi tiết.
      </div>
    </div>

    <div class="inspector-card">
      <h4 class="inspector-title">Chi tiết đồ vật</h4>
      <div id="inspectorEmpty" style="font-size:13px; color:#64748b;">
        Bấm vào một khối trên sơ đồ phòng để xem thông số, đổi kích thước hoặc xóa đồ vật.
      </div>
      <div id="inspectorForm" style="display:none;">
        <div class="field-group">
          <label>Tên đồ vật</label>
          <input type="text" id="objName" oninput="updateSelectedFromForm()" />
        </div>
        <div class="field-group">
          <label>Phân loại</label>
          <select id="objCategory" onchange="updateSelectedFromForm()">
            <option value="bed">Giường ngủ (bed)</option>
            <option value="desk">Bàn làm việc (desk)</option>
            <option value="chair">Ghế (chair)</option>
            <option value="wardrobe">Tủ quần áo (wardrobe)</option>
            <option value="nightstand">Tab đầu giường (nightstand)</option>
            <option value="shoerack">Kệ giày / Kệ đồ (shoerack)</option>
            <option value="window">Cửa sổ (window)</option>
            <option value="door">Cửa ra vào (door)</option>
            <option value="other">Khác (other)</option>
          </select>
        </div>
        <div class="row-2">
          <div class="field-group">
            <label>Tọa độ X (m)</label>
            <input type="number" step="0.1" id="objX" oninput="updateSelectedFromForm()" />
          </div>
          <div class="field-group">
            <label>Tọa độ Y (m)</label>
            <input type="number" step="0.1" id="objY" oninput="updateSelectedFromForm()" />
          </div>
        </div>
        <div class="row-2">
          <div class="field-group">
            <label>Chiều rộng W (m)</label>
            <input type="number" step="0.1" min="0.2" id="objW" oninput="updateSelectedFromForm()" />
          </div>
          <div class="field-group">
            <label>Chiều sâu D (m)</label>
            <input type="number" step="0.1" min="0.2" id="objD" oninput="updateSelectedFromForm()" />
          </div>
        </div>
        <div class="action-row">
          <button class="btn btn-rotate" onclick="rotateSelected()">↻ Xoay 90°</button>
          <button class="btn btn-danger" onclick="deleteSelected()">🗑 Xóa</button>
        </div>
      </div>
    </div>
  </div>

  <script>
    const COLORS = {
      bed: "#c7d2fe", desk: "#bbf7d0", chair: "#ddd6fe", wardrobe: "#fde68a",
      nightstand: "#fed7aa", shoerack: "#e2e8f0", window: "#bae6fd", door: "#fecdd3", other: "#f1f5f9"
    };

    const canvas = document.getElementById("roomCanvas");
    const ctx = canvas.getContext("2d");

    let state = null;
    let currentScanVersion = -1;
    let SCALE = 100;
    let selectedIdx = null;
    let dragMode = null;
    let dragOffset = { x: 0, y: 0 };

    function sendToStreamlit(type, data) {
      window.parent.postMessage(Object.assign({ isStreamlitMessage: true, type: type }, data), "*");
    }

    window.addEventListener("message", (event) => {
      if (event.data.type === "streamlit:render") {
        const args = event.data.args;
        if (!state || currentScanVersion !== args.scan_version || state.roomW !== args.room_w || state.roomD !== args.room_d) {
          currentScanVersion = args.scan_version;
          state = {
            roomW: args.room_w,
            roomD: args.room_d,
            activeKey: args.active_key,
            options: JSON.parse(JSON.stringify(args.options_data))
          };
          selectedIdx = null;
        }
        SCALE = Math.min(460 / state.roomW, 460 / state.roomD);
        canvas.width = state.roomW * SCALE;
        canvas.height = state.roomD * SCALE;
        renderTabs();
        updateInspector();
        draw();
        sendToStreamlit("streamlit:setFrameHeight", { height: document.body.scrollHeight + 20 });
      }
    });

    sendToStreamlit("streamlit:componentReady", { apiVersion: 1 });

    function getCurrentObjects() {
      return state.options[state.activeKey].objects;
    }

    function renderTabs() {
      const container = document.getElementById("optionTabs");
      container.innerHTML = "";
      Object.keys(state.options).forEach(key => {
        const opt = state.options[key];
        const btn = document.createElement("button");
        btn.className = "tab-btn" + (key === state.activeKey ? " active" : "");
        btn.textContent = opt.label;
        btn.onclick = () => {
          state.activeKey = key;
          selectedIdx = null;
          renderTabs();
          updateInspector();
          draw();
          syncToStreamlit(false);
        };
        container.appendChild(btn);
      });
    }

    function snap(val) { return Math.round(val * 10) / 10; }

    function clampObj(obj) {
      obj.w = Math.max(0.2, Math.min(state.roomW, snap(obj.w)));
      obj.d = Math.max(0.2, Math.min(state.roomD, snap(obj.d)));
      obj.x = Math.max(0, Math.min(snap(state.roomW - obj.w), snap(obj.x)));
      obj.y = Math.max(0, Math.min(snap(state.roomD - obj.d), snap(obj.y)));
    }

    function computeMetrics(objs) {
      let totalArea = 0, overlapArea = 0;
      for (let i = 0; i < objs.length; i++) {
        if (objs[i].category === "window") continue;
        totalArea += objs[i].w * objs[i].d;
        for (let j = i + 1; j < objs.length; j++) {
          if (objs[j].category === "window") continue;
          const ox = Math.max(0, Math.min(objs[i].x + objs[i].w, objs[j].x + objs[j].w) - Math.max(objs[i].x, objs[j].x));
          const oy = Math.max(0, Math.min(objs[i].y + objs[i].d, objs[j].y + objs[j].d) - Math.max(objs[i].y, objs[j].y));
          overlapArea += ox * oy;
        }
      }
      const roomArea = state.roomW * state.roomD;
      const overlapPct = ((overlapArea / roomArea) * 100).toFixed(1);
      const freePct = Math.max(0, (100 - ((totalArea - overlapArea) / roomArea) * 100)).toFixed(1);
      const elOv = document.getElementById("metricOverlap");
      elOv.textContent = `Chồng lấn: ${overlapPct}%`;
      elOv.className = overlapArea > 0.01 ? "metric-warn" : "metric-ok";
      document.getElementById("metricWalkway").textContent = `Sàn trống: ${freePct}%`;
      document.getElementById("metricCount").textContent = `Số vật thể: ${objs.length}`;
    }

    function draw() {
      if (!state) return;
      const objs = getCurrentObjects();
      computeMetrics(objs);
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      ctx.strokeStyle = "#e2e8f0";
      ctx.lineWidth = 1;
      for (let x = 0; x <= state.roomW; x += 0.5) {
        ctx.beginPath(); ctx.moveTo(x * SCALE, 0); ctx.lineTo(x * SCALE, canvas.height); ctx.stroke();
      }
      for (let y = 0; y <= state.roomD; y += 0.5) {
        ctx.beginPath(); ctx.moveTo(0, y * SCALE); ctx.lineTo(canvas.width, y * SCALE); ctx.stroke();
      }

      objs.forEach((obj, idx) => {
        const px = obj.x * SCALE;
        const py = canvas.height - (obj.y + obj.d) * SCALE;
        const pw = obj.w * SCALE;
        const ph = obj.d * SCALE;

        ctx.fillStyle = COLORS[obj.category] || COLORS.other;
        ctx.fillRect(px, py, pw, ph);

        ctx.lineWidth = idx === selectedIdx ? 2.5 : 1.5;
        ctx.strokeStyle = idx === selectedIdx ? "#2563eb" : "#334155";
        ctx.strokeRect(px, py, pw, ph);

        ctx.fillStyle = "#0f172a";
        ctx.font = "600 11px Inter, sans-serif";
        ctx.textAlign = "center";
        ctx.fillText(obj.name, px + pw / 2, py + ph / 2 - 2, pw - 6);
        ctx.font = "10px Inter, sans-serif";
        ctx.fillStyle = "#475569";
        ctx.fillText(`(${obj.w}x${obj.d}m)`, px + pw / 2, py + ph / 2 + 11, pw - 6);

        if (idx === selectedIdx) {
          ctx.fillStyle = "#2563eb";
          ctx.fillRect(px + pw - 9, py + ph - 9, 9, 9);
        }
      });
    }

    function getMouseMeters(evt) {
      const rect = canvas.getBoundingClientRect();
      return {
        mx: (evt.clientX - rect.left) / SCALE,
        my: (canvas.height - (evt.clientY - rect.top)) / SCALE
      };
    }

    canvas.addEventListener("mousedown", (e) => {
      const { mx, my } = getMouseMeters(e);
      const objs = getCurrentObjects();

      if (selectedIdx !== null && objs[selectedIdx]) {
        const o = objs[selectedIdx];
        if (Math.abs(mx - (o.x + o.w)) <= 0.18 && Math.abs(my - o.y) <= 0.18) {
          dragMode = "resize";
          return;
        }
      }

      let found = null;
      for (let i = objs.length - 1; i >= 0; i--) {
        const o = objs[i];
        if (mx >= o.x && mx <= o.x + o.w && my >= o.y && my <= o.y + o.d) {
          found = i;
          break;
        }
      }
      selectedIdx = found;
      if (found !== null) {
        dragMode = "move";
        dragOffset.x = mx - objs[found].x;
        dragOffset.y = my - objs[found].y;
      }
      updateInspector();
      draw();
    });

    window.addEventListener("mousemove", (e) => {
      if (!dragMode || selectedIdx === null) return;
      const { mx, my } = getMouseMeters(e);
      const o = getCurrentObjects()[selectedIdx];
      if (dragMode === "move") {
        o.x = mx - dragOffset.x;
        o.y = my - dragOffset.y;
      } else if (dragMode === "resize") {
        o.w = mx - o.x;
        o.d = (o.y + o.d) - my;
        o.y = my;
      }
      clampObj(o);
      updateInspector();
      draw();
    });

    window.addEventListener("mouseup", () => {
      if (dragMode) {
        dragMode = null;
        syncToStreamlit(false);
      }
    });

    function updateInspector() {
      const emptyEl = document.getElementById("inspectorEmpty");
      const formEl = document.getElementById("inspectorForm");
      const objs = getCurrentObjects();
      if (selectedIdx === null || !objs[selectedIdx]) {
        emptyEl.style.display = "block";
        formEl.style.display = "none";
        return;
      }
      emptyEl.style.display = "none";
      formEl.style.display = "block";
      const o = objs[selectedIdx];
      document.getElementById("objName").value = o.name;
      document.getElementById("objCategory").value = o.category;
      document.getElementById("objX").value = o.x;
      document.getElementById("objY").value = o.y;
      document.getElementById("objW").value = o.w;
      document.getElementById("objD").value = o.d;
    }

    function updateSelectedFromForm() {
      if (selectedIdx === null) return;
      const o = getCurrentObjects()[selectedIdx];
      o.name = document.getElementById("objName").value;
      o.category = document.getElementById("objCategory").value;
      o.x = parseFloat(document.getElementById("objX").value) || 0;
      o.y = parseFloat(document.getElementById("objY").value) || 0;
      o.w = parseFloat(document.getElementById("objW").value) || 0.4;
      o.d = parseFloat(document.getElementById("objD").value) || 0.4;
      clampObj(o);
      draw();
      syncToStreamlit(false);
    }

    function addNewObject() {
      const objs = getCurrentObjects();
      objs.push({
        name: "Đồ vật mới " + (objs.length + 1),
        category: "other",
        x: snap(state.roomW / 2 - 0.3),
        y: snap(state.roomD / 2 - 0.3),
        w: 0.6,
        d: 0.6
      });
      selectedIdx = objs.length - 1;
      updateInspector();
      draw();
      syncToStreamlit(false);
    }

    function rotateSelected() {
      if (selectedIdx === null) return;
      const o = getCurrentObjects()[selectedIdx];
      const tmp = o.w; o.w = o.d; o.d = tmp;
      clampObj(o);
      updateInspector();
      draw();
      syncToStreamlit(false);
    }

    function deleteSelected() {
      if (selectedIdx === null) return;
      getCurrentObjects().splice(selectedIdx, 1);
      selectedIdx = null;
      updateInspector();
      draw();
      syncToStreamlit(false);
    }

    function syncToStreamlit(confirmed) {
      sendToStreamlit("streamlit:setComponentValue", {
        value: {
          confirmed: confirmed,
          activeKey: state.activeKey,
          selectedLayout: state.options[state.activeKey],
          allOptions: state.options
        }
      });
    }
  </script>
</body>
</html>
"""

with open(os.path.join(COMPONENT_DIR, "index.html"), "w", encoding="utf-8") as f:
    f.write(HTML_CONTENT)

_studio_component = components.declare_component("bedroom_interactive_studio", path=COMPONENT_DIR)


def render_interactive_studio(
    room_w: float,
    room_d: float,
    options_data: dict,
    active_key: str = "option_1",
    scan_version: int = 0
):
    """
    Component hai chiều trả về dict trực tiếp cho Python mỗi khi người dùng kéo thả, đổi option hoặc bấm Chốt.
    """
    return _studio_component(
        room_w=room_w,
        room_d=room_d,
        options_data=options_data,
        active_key=active_key,
        scan_version=scan_version,
        default=None,
        key="interactive_room_studio"
    )