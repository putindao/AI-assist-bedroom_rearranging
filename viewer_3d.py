import json
import streamlit.components.v1 as components


def render_3d_room_viewer(
    room_w: float,
    room_d: float,
    layout_objects: list,
    camera_angle: str = "Góc cửa chính nhìn vào",
    height_px: int = 440,
):
    """
    Vẽ mô hình phòng ngủ 3D bằng Engine phép chiếu 3D thuần HTML5 Canvas:
    - Không bị lỗi WebGL / trắng xám khi nằm trong st.tabs
    - Dựng khối hình hộp chữ nhật 3D (W x D x H) + độ cao cách sàn (elevation)
    - Hỗ trợ xoay 360°, nghiêng góc nhìn, zoom, click xem kích thước chi tiết
    """
    payload = json.dumps({
        "roomW": float(room_w),
        "roomD": float(room_d),
        "objects": layout_objects or [],
        "cameraAngle": camera_angle,
    }, ensure_ascii=False)

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta charset="utf-8" />
    <style>
      * {{ box-sizing: border-box; font-family: 'Inter', -apple-system, sans-serif; }}
      html, body {{
        margin: 0; padding: 0; width: 100%; height: {height_px}px;
        overflow: hidden; background: #e2e8f0;
      }}
      #wrap {{ position: relative; width: 100%; height: 100%; }}
      canvas {{ width: 100%; height: 100%; display: block; cursor: grab; }}
      canvas:active {{ cursor: grabbing; }}
      #hud-top {{
        position: absolute; top: 10px; left: 10px; right: 10px; z-index: 10;
        display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; pointer-events: none;
      }}
      .badge {{
        background: rgba(15, 23, 42, 0.85); color: #f8fafc; padding: 7px 12px;
        border-radius: 8px; font-size: 12px; pointer-events: auto;
      }}
      #selected-info {{
        background: rgba(37, 99, 235, 0.95); color: #ffffff; padding: 8px 12px;
        border-radius: 8px; font-size: 12px; display: none; pointer-events: auto;
        box-shadow: 0 4px 12px rgba(0,0,0,0.18);
      }}
      #cam-bar {{
        position: absolute; bottom: 10px; left: 10px; z-index: 10;
        display: flex; gap: 6px; flex-wrap: wrap;
      }}
      button {{
        background: rgba(15, 23, 42, 0.86); color: #f8fafc; border: 1px solid rgba(255,255,255,0.2);
        padding: 6px 10px; border-radius: 6px; font-size: 11px; font-weight: 600; cursor: pointer;
      }}
      button:hover {{ background: #2563eb; }}
    </style>
    </head>
    <body>
      <div id="wrap">
        <div id="hud-top">
          <div class="badge">🎥 <b>{camera_angle}</b> • Kéo chuột xoay 360° • Cuộn zoom • Click hộp xem kích thước</div>
          <div id="selected-info"></div>
        </div>
        <canvas id="c3d"></canvas>
        <div id="cam-bar">
          <button onclick="setPreset('Góc cửa chính nhìn vào')">🚪 Cửa chính</button>
          <button onclick="setPreset('Góc cửa sổ nhìn ra')">🪟 Cửa sổ</button>
          <button onclick="setPreset('Góc giường ngủ')">🛏️ Góc giường</button>
          <button onclick="setPreset('Góc bàn làm việc')">💻 Góc bàn</button>
          <button onclick="setPreset('top')">📐 Nhìn từ trên</button>
        </div>
      </div>

      <script>
        const DATA = {payload};
        const canvas = document.getElementById("c3d");
        const ctx = canvas.getContext("2d");

        // Bảng màu 3 mặt (mặt trên sáng, mặt trái trung bình, mặt phải tối) tạo khối 3D nổi
        const PALETTE = {{
          bed:        {{ top: "#a5b4fc", left: "#818cf8", right: "#6366f1" }},
          desk:       {{ top: "#6ee7b7", left: "#34d399", right: "#10b981" }},
          chair:      {{ top: "#c4b5fd", left: "#a78bfa", right: "#8b5cf6" }},
          wardrobe:   {{ top: "#fcd34d", left: "#fbbf24", right: "#f59e0b" }},
          nightstand: {{ top: "#fdba74", left: "#fb923c", right: "#f97316" }},
          shoerack:   {{ top: "#cbd5e1", left: "#94a3b8", right: "#64748b" }},
          window:     {{ top: "#7dd3fc", left: "#38bdf8", right: "#0284c7" }},
          door:       {{ top: "#fda4af", left: "#fb7185", right: "#e11d48" }},
          other:      {{ top: "#93c5fd", left: "#60a5fa", right: "#3b82f6" }}
        }};

        let yaw = -0.65;   // Góc xoay ngang (radian)
        let pitch = 0.58;  // Góc nghiêng từ trên xuống (radian)
        let zoom = 1.0;
        let selectedIndex = -1;
        let hitPolygons = [];

        function setPreset(angle) {{
          if (angle.includes("cửa sổ")) {{
            yaw = 2.55; pitch = 0.55;
          }} else if (angle.includes("giường")) {{
            yaw = -2.2; pitch = 0.55;
          }} else if (angle.includes("bàn")) {{
            yaw = 0.85; pitch = 0.55;
          }} else if (angle === "top") {{
            yaw = 0.0; pitch = 1.48;
          }} else {{
            // Góc cửa chính nhìn vào
            yaw = -0.62; pitch = 0.58;
          }}
          draw();
        }}

        // Chiếu điểm 3D (wx, wy=cao, wz) sang tọa độ màn hình 2D
        function project(wx, wy, wz, cx, cy, scale) {{
          const rx = wx * Math.cos(yaw) - wz * Math.sin(yaw);
          const rz = wx * Math.sin(yaw) + wz * Math.cos(yaw);
          const ry = wy * Math.cos(pitch) - rz * Math.sin(pitch);
          const depth = wy * Math.sin(pitch) + rz * Math.cos(pitch);
          const persp = 12 / (12 + depth * 0.35);
          return {{
            x: cx + rx * scale * persp,
            y: cy - ry * scale * persp,
            depth: depth
          }};
        }}

        function drawPoly(pts, fill, stroke = "#1e293b", lineWidth = 1.3, alpha = 1.0) {{
          ctx.save();
          ctx.globalAlpha = alpha;
          ctx.beginPath();
          ctx.moveTo(pts[0].x, pts[0].y);
          for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i].x, pts[i].y);
          ctx.closePath();
          ctx.fillStyle = fill;
          ctx.fill();
          ctx.strokeStyle = stroke;
          ctx.lineWidth = lineWidth;
          ctx.stroke();
          ctx.restore();
        }}

        function drawBox3D(x0, y0, z0, w, d, h, colors, alpha = 0.96, isSelected = false) {{
          // 8 đỉnh của hình hộp chữ nhật trong không gian 3D (y là trục đứng)
          const p000 = [x0,     y0,     z0];
          const p100 = [x0 + w, y0,     z0];
          const p101 = [x0 + w, y0,     z0 + d];
          const p001 = [x0,     y0,     z0 + d];
          const p010 = [x0,     y0 + h, z0];
          const p110 = [x0 + w, y0 + h, z0];
          const p111 = [x0 + w, y0 + h, z0 + d];
          const p011 = [x0,     y0 + h, z0 + d];

          const faces = [
            {{ name: "top",    verts: [p010, p110, p111, p011], color: colors.top }},
            {{ name: "bottom", verts: [p000, p100, p101, p001], color: colors.right }},
            {{ name: "front",  verts: [p001, p101, p111, p011], color: colors.left }},
            {{ name: "back",   verts: [p000, p100, p110, p010], color: colors.left }},
            {{ name: "right",  verts: [p100, p101, p111, p110], color: colors.right }},
            {{ name: "left",   verts: [p000, p001, p011, p010], color: colors.right }},
          ];

          return faces.map(f => {{
            const projVerts = f.verts.map(v => project(v[0], v[1], v[2], canvas._cx, canvas._cy, canvas._scale));
            const avgDepth = projVerts.reduce((s, p) => s + p.depth, 0) / 4;
            return {{
              pts: projVerts,
              color: f.color,
              depth: avgDepth,
              alpha: alpha,
              stroke: isSelected ? "#2563eb" : "#1e293b",
              lineWidth: isSelected ? 2.4 : 1.2
            }};
          }});
        }}

        function draw() {{
          const rect = canvas.getBoundingClientRect();
          const W = Math.max(300, rect.width || 640);
          const H = Math.max(300, rect.height || {height_px});
          const dpr = window.devicePixelRatio || 1;
          if (canvas.width !== Math.round(W * dpr) || canvas.height !== Math.round(H * dpr)) {{
            canvas.width = Math.round(W * dpr);
            canvas.height = Math.round(H * dpr);
          }}
          ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
          ctx.clearRect(0, 0, W, H);

          const maxDim = Math.max(DATA.roomW, DATA.roomD);
          const scale = (Math.min(W, H) * 0.62 / maxDim) * zoom;
          const cx = W * 0.5;
          const cy = H * 0.58;
          canvas._cx = cx;
          canvas._cy = cy;
          canvas._scale = scale;

          const halfW = DATA.roomW / 2;
          const halfD = DATA.roomD / 2;

          // 1. Vẽ sàn phòng 3D
          const floorPts = [
            project(-halfW, 0, -halfD, cx, cy, scale),
            project( halfW, 0, -halfD, cx, cy, scale),
            project( halfW, 0,  halfD, cx, cy, scale),
            project(-halfW, 0,  halfD, cx, cy, scale),
          ];
          drawPoly(floorPts, "#e7cfa8", "#475569", 2.5);

          // Lưới chia ô 0.5m trên sàn
          ctx.strokeStyle = "rgba(100, 116, 139, 0.35)";
          ctx.lineWidth = 1;
          for (let x = 0; x <= DATA.roomW; x += 0.5) {{
            const a = project(x - halfW, 0, -halfD, cx, cy, scale);
            const b = project(x - halfW, 0,  halfD, cx, cy, scale);
            ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
          }}
          for (let z = 0; z <= DATA.roomD; z += 0.5) {{
            const a = project(-halfW, 0, z - halfD, cx, cy, scale);
            const b = project( halfW, 0, z - halfD, cx, cy, scale);
            ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
          }}

          // 2. Vẽ 2 bức tường bao (tường sau Y=roomD và tường trái X=0)
          const wallH = 2.6;
          const backWallPts = [
            project(-halfW, 0,     -halfD, cx, cy, scale),
            project( halfW, 0,     -halfD, cx, cy, scale),
            project( halfW, wallH, -halfD, cx, cy, scale),
            project(-halfW, wallH, -halfD, cx, cy, scale),
          ];
          drawPoly(backWallPts, "rgba(248, 250, 252, 0.72)", "#64748b", 1.8);

          const leftWallPts = [
            project(-halfW, 0,     -halfD, cx, cy, scale),
            project(-halfW, 0,      halfD, cx, cy, scale),
            project(-halfW, wallH,  halfD, cx, cy, scale),
            project(-halfW, wallH, -halfD, cx, cy, scale),
          ];
          drawPoly(leftWallPts, "rgba(241, 245, 249, 0.72)", "#64748b", 1.8);

          // 3. Dựng tất cả khối hộp 3D của đồ vật & sắp xếp theo chiều sâu (Painter's Algorithm)
          let allFaces = [];
          let labels = [];
          hitPolygons = [];

          (DATA.objects || []).forEach((obj, idx) => {{
            const w = Math.max(0.1, parseFloat(obj.w) || 0.5);
            const d = Math.max(0.1, parseFloat(obj.d) || 0.5);
            const h = Math.max(0.03, parseFloat(obj.h) || 0.6);
            const elev = Math.max(0.0, parseFloat(obj.elevation) || 0.0);

            // Chuyển tọa độ 2D (0,0 ở góc dưới-trái) sang tọa độ tâm 3D
            const wx0 = parseFloat(obj.x) - halfW;
            const wz0 = halfD - (parseFloat(obj.y) + d);

            const colors = PALETTE[obj.category] || PALETTE.other;
            const alpha = obj.category === "window" ? 0.65 : 0.96;
            const isSel = idx === selectedIndex;

            const boxFaces = drawBox3D(wx0, elev, wz0, w, d, h, colors, alpha, isSel);
            const boxDepth = boxFaces.reduce((s, f) => s + f.depth, 0) / boxFaces.length;

            boxFaces.forEach(f => {{
              f.objIdx = idx;
              f.boxDepth = boxDepth;
              allFaces.push(f);
            }});

            const topCenter = project(wx0 + w / 2, elev + h + 0.12, wz0 + d / 2, cx, cy, scale);
            labels.push({{
              x: topCenter.x,
              y: topCenter.y,
              depth: boxDepth,
              name: obj.name || "Đồ vật",
              dim: `${{w}}×${{d}}×${{h}}m`,
              isSel: isSel
            }});
          }});

          // Sắp xếp từ xa tới gần để vẽ chồng lớp 3D chuẩn xác
          allFaces.sort((a, b) => (b.boxDepth - a.boxDepth) || (b.depth - a.depth));
          allFaces.forEach(f => {{
            drawPoly(f.pts, f.color, f.stroke, f.lineWidth, f.alpha);
            hitPolygons.push({{ pts: f.pts, objIdx: f.objIdx }});
          }});

          // 4. Vẽ nhãn tên + kích thước 3D nổi phía trên từng khối
          labels.sort((a, b) => b.depth - a.depth);
          labels.forEach(lb => {{
            ctx.font = "bold 11px Inter, sans-serif";
            const textW = Math.max(ctx.measureText(lb.name).width, ctx.measureText(lb.dim).width) + 14;
            const boxH = 30;
            const bx = lb.x - textW / 2;
            const by = lb.y - boxH;

            ctx.fillStyle = lb.isSel ? "rgba(37, 99, 235, 0.95)" : "rgba(15, 23, 42, 0.82)";
            ctx.beginPath();
            ctx.roundRect(bx, by, textW, boxH, 6);
            ctx.fill();

            ctx.fillStyle = "#ffffff";
            ctx.textAlign = "center";
            ctx.fillText(lb.name, lb.x, by + 13);
            ctx.fillStyle = "#93c5fd";
            ctx.font = "600 10px Inter, sans-serif";
            ctx.fillText(lb.dim, lb.x, by + 25);
          }});
        }}

        // Tương tác chuột: Kéo xoay 360°, cuộn zoom, click chọn khối
        let dragging = false;
        let moved = false;
        let lastX = 0, lastY = 0;

        canvas.addEventListener("mousedown", (e) => {{
          dragging = true;
          moved = false;
          lastX = e.clientX;
          lastY = e.clientY;
        }});

        window.addEventListener("mousemove", (e) => {{
          if (!dragging) return;
          const dx = e.clientX - lastX;
          const dy = e.clientY - lastY;
          if (Math.abs(dx) > 2 || Math.abs(dy) > 2) moved = true;
          lastX = e.clientX;
          lastY = e.clientY;
          yaw += dx * 0.01;
          pitch = Math.max(0.12, Math.min(1.5, pitch + dy * 0.01));
          draw();
        }});

        window.addEventListener("mouseup", (e) => {{
          if (dragging && !moved) {{
            handleClick(e);
          }}
          dragging = false;
        }});

        canvas.addEventListener("wheel", (e) => {{
          e.preventDefault();
          zoom = Math.max(0.5, Math.min(2.2, zoom - e.deltaY * 0.001));
          draw();
        }}, {{ passive: false }});

        function pointInPoly(px, py, pts) {{
          let inside = false;
          for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {{
            const xi = pts[i].x, yi = pts[i].y;
            const xj = pts[j].x, yj = pts[j].y;
            const intersect = ((yi > py) !== (yj > py)) && (px < (xj - xi) * (py - yi) / (yj - yi + 1e-9) + xi);
            if (intersect) inside = !inside;
          }}
          return inside;
        }}

        function handleClick(e) {{
          const rect = canvas.getBoundingClientRect();
          const px = e.clientX - rect.left;
          const py = e.clientY - rect.top;
          let found = -1;
          for (let i = hitPolygons.length - 1; i >= 0; i--) {{
            if (pointInPoly(px, py, hitPolygons[i].pts)) {{
              found = hitPolygons[i].objIdx;
              break;
            }}
          }}
          selectedIndex = found;
          const infoBox = document.getElementById("selected-info");
          if (found >= 0 && DATA.objects[found]) {{
            const d = DATA.objects[found];
            infoBox.style.display = "block";
            infoBox.innerHTML = `<b>${{d.name}}</b> (${{d.category}})<br/>Kích thước 3D: <b>${{d.w}}m × ${{d.d}}m × ${{d.h || 0.6}}m</b><br/>Vị trí (X, Y): (${{d.x}}m, ${{d.y}}m) • Cao sàn: ${{d.elevation || 0}}m`;
          }} else {{
            infoBox.style.display = "none";
          }}
          draw();
        }}

        if (typeof ResizeObserver !== "undefined") {{
          new ResizeObserver(() => draw()).observe(document.getElementById("wrap"));
        }}
        window.addEventListener("resize", draw);

        setPreset(DATA.cameraAngle);
      </script>
    </body>
    </html>
    """
    components.html(html, height=height_px, scrolling=False)