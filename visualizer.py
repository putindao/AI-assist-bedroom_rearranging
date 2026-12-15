import json
import math
import streamlit.components.v1 as components


def compute_move_steps(initial_objects: list, final_objects: list) -> list:
    """
    So sánh layout ban đầu và layout chốt ở Bước 2 để sinh danh sách các bước di dời tối ưu.
    Ưu tiên di chuyển đồ nhỏ trước (tạo không gian trống) rồi mới đẩy đồ nội thất lớn.
    """
    init_map = {obj["name"]: obj for obj in initial_objects}
    moves = []
    for f_obj in final_objects:
        name = f_obj["name"]
        if name not in init_map or f_obj.get("category") in ("window", "door"):
            continue
        i_obj = init_map[name]
        dx = round(f_obj["x"] - i_obj["x"], 2)
        dy = round(f_obj["y"] - i_obj["y"], 2)
        dist = math.hypot(dx, dy)
        if dist >= 0.15:
            area = f_obj["w"] * f_obj["d"]
            moves.append({
                "name": name,
                "category": f_obj.get("category", "other"),
                "fromX": i_obj["x"], "fromY": i_obj["y"],
                "fromW": i_obj["w"], "fromD": i_obj["d"],
                "toX": f_obj["x"], "toY": f_obj["y"],
                "toW": f_obj["w"], "toD": f_obj["d"],
                "dx": dx, "dy": dy,
                "area": area,
                "instruction": f"Di chuyển {name} từ ({i_obj['x']}m, {i_obj['y']}m) đến ({f_obj['x']}m, {f_obj['y']}m)."
            })
    moves.sort(key=lambda m: m["area"])
    for idx, m in enumerate(moves, start=1):
        m["step"] = idx
    return moves


def render_animated_moving_guide(room_w: float, room_d: float, initial_objects: list, final_objects: list):
    """
    Bước 4: Bản đồ 2D thể hiện mũi tên di chuyển đánh số + Nút bấm từng bước + Animation mượt mà.
    """
    moves = compute_move_steps(initial_objects, final_objects)
    payload = json.dumps({
        "roomW": room_w,
        "roomD": room_d,
        "initialObjects": initial_objects,
        "finalObjects": final_objects,
        "moves": moves
    }, ensure_ascii=False)

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta charset="utf-8" />
    <style>
      * {{ box-sizing: border-box; font-family: 'Inter', sans-serif; }}
      body {{ margin: 0; padding: 12px; background: #f8fafc; color: #0f172a; }}
      .guide-grid {{ display: grid; grid-template-columns: 1fr 340px; gap: 16px; }}
      @media (max-width: 820px) {{ .guide-grid {{ grid-template-columns: 1fr; }} }}
      .card {{
        background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 16px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.04);
      }}
      .controls {{ display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 12px; align-items: center; }}
      button {{
        padding: 8px 12px; border-radius: 8px; border: 1px solid #cbd5e1; background: #fff;
        font-weight: 600; font-size: 13px; cursor: pointer;
      }}
      button:hover {{ background: #f1f5f9; }}
      button.primary {{ background: #2563eb; color: #fff; border-color: #2563eb; }}
      button.play {{ background: #10b981; color: #fff; border-color: #10b981; }}
      canvas {{ border: 3px solid #1e293b; border-radius: 4px; display: block; margin: 0 auto; background: #fff; }}
      .step-item {{
        padding: 10px 12px; border-radius: 8px; border: 1px solid #e2e8f0; margin-bottom: 8px;
        font-size: 13px; cursor: pointer; transition: all 0.15s;
      }}
      .step-item.active {{ background: #eff6ff; border-color: #3b82f6; font-weight: 600; }}
      .step-item.done {{ background: #f0fdf4; border-color: #86efac; color: #166534; }}
    </style>
    </head>
    <body>
      <div class="guide-grid">
        <div class="card">
          <div class="controls">
            <button onclick="prevStep()">⏮ Bước trước</button>
            <button class="play" id="playBtn" onclick="togglePlay()">▶ Chạy Animation</button>
            <button class="primary" onclick="nextStep()">⏭ Bước tiếp theo</button>
            <button onclick="showAllArrows()">🗺 Hiện tất cả mũi tên</button>
          </div>
          <canvas id="moveCanvas" width="460" height="460"></canvas>
        </div>

        <div class="card">
          <h4 style="margin:0 0 10px 0;">Thứ tự di dời (${{moves.length}} bước)</h4>
          <div id="stepList"></div>
        </div>
      </div>

      <script>
        const DATA = {payload};
        const canvas = document.getElementById("moveCanvas");
        const ctx = canvas.getContext("2d");
        const SCALE = Math.min(440 / DATA.roomW, 440 / DATA.roomD);
        canvas.width = DATA.roomW * SCALE;
        canvas.height = DATA.roomD * SCALE;

        let currentStep = 0;
        let animProgress = 1;
        let isPlaying = false;

        function drawArrow(fromX, fromY, toX, toY, label) {{
          ctx.save();
          ctx.strokeStyle = "#ef4444";
          ctx.fillStyle = "#ef4444";
          ctx.lineWidth = 2.5;
          ctx.beginPath();
          ctx.moveTo(fromX, fromY);
          ctx.lineTo(toX, toY);
          ctx.stroke();

          const angle = Math.atan2(toY - fromY, toX - fromX);
          const head = 10;
          ctx.beginPath();
          ctx.moveTo(toX, toY);
          ctx.lineTo(toX - head * Math.cos(angle - Math.PI / 6), toY - head * Math.sin(angle - Math.PI / 6));
          ctx.lineTo(toX - head * Math.cos(angle + Math.PI / 6), toY - head * Math.sin(angle + Math.PI / 6));
          ctx.closePath();
          ctx.fill();

          const midX = (fromX + toX) / 2;
          const midY = (fromY + toY) / 2;
          ctx.beginPath();
          ctx.arc(midX, midY, 11, 0, Math.PI * 2);
          ctx.fillStyle = "#dc2626";
          ctx.fill();
          ctx.fillStyle = "#fff";
          ctx.font = "bold 11px Inter, sans-serif";
          ctx.textAlign = "center";
          ctx.textBaseline = "middle";
          ctx.fillText(label, midX, midY);
          ctx.restore();
        }}

        function renderScene() {{
          ctx.clearRect(0, 0, canvas.width, canvas.height);

          ctx.strokeStyle = "#f1f5f9";
          for (let x = 0; x <= DATA.roomW; x += 0.5) {{
            ctx.beginPath(); ctx.moveTo(x * SCALE, 0); ctx.lineTo(x * SCALE, canvas.height); ctx.stroke();
          }}
          for (let y = 0; y <= DATA.roomD; y += 0.5) {{
            ctx.beginPath(); ctx.moveTo(0, y * SCALE); ctx.lineTo(canvas.width, y * SCALE); ctx.stroke();
          }}

          const moveMap = {{}};
          DATA.moves.forEach(m => {{ moveMap[m.name] = m; }});

          DATA.initialObjects.forEach(obj => {{
            let x = obj.x, y = obj.y, w = obj.w, d = obj.d;
            let isMovingNow = false;
            const m = moveMap[obj.name];

            if (m) {{
              if (currentStep === -1 || m.step < currentStep) {{
                x = m.toX; y = m.toY; w = m.toW; d = m.toD;
              }} else if (m.step === currentStep) {{
                isMovingNow = true;
                x = m.fromX + (m.toX - m.fromX) * animProgress;
                y = m.fromY + (m.toY - m.fromY) * animProgress;
                w = m.fromW + (m.toW - m.fromW) * animProgress;
                d = m.fromD + (m.toD - m.fromD) * animProgress;

                const gx = m.fromX * SCALE;
                const gy = canvas.height - (m.fromY + m.fromD) * SCALE;
                ctx.save();
                ctx.setLineDash([4, 4]);
                ctx.strokeStyle = "#94a3b8";
                ctx.strokeRect(gx, gy, m.fromW * SCALE, m.fromD * SCALE);
                ctx.restore();
              }}
            }}

            const px = x * SCALE;
            const py = canvas.height - (y + d) * SCALE;
            ctx.fillStyle = isMovingNow ? "#fef08a" : "#e2e8f0";
            ctx.fillRect(px, py, w * SCALE, d * SCALE);
            ctx.strokeStyle = isMovingNow ? "#ea580c" : "#334155";
            ctx.lineWidth = isMovingNow ? 2.5 : 1.2;
            ctx.strokeRect(px, py, w * SCALE, d * SCALE);

            ctx.fillStyle = "#0f172a";
            ctx.font = "600 11px Inter, sans-serif";
            ctx.textAlign = "center";
            ctx.fillText(obj.name, px + (w * SCALE) / 2, py + (d * SCALE) / 2 + 4, w * SCALE - 4);
          }});

          DATA.moves.forEach(m => {{
            if (currentStep === -1 || m.step === currentStep) {{
              const fx = (m.fromX + m.fromW / 2) * SCALE;
              const fy = canvas.height - (m.fromY + m.fromD / 2) * SCALE;
              const tx = (m.toX + m.toW / 2) * SCALE;
              const ty = canvas.height - (m.toY + m.toD / 2) * SCALE;
              drawArrow(fx, fy, tx, ty, m.step);
            }}
          }});
          renderStepList();
        }}

        function renderStepList() {{
          const list = document.getElementById("stepList");
          list.innerHTML = "";
          if (DATA.moves.length === 0) {{
            list.innerHTML = "<div style='font-size:13px;color:#64748b;'>Không có vật dụng nào cần di chuyển.</div>";
            return;
          }}
          DATA.moves.forEach(m => {{
            const div = document.createElement("div");
            div.className = "step-item" + (m.step === currentStep ? " active" : (currentStep > m.step || currentStep === -1 ? " done" : ""));
            div.innerHTML = `<b>Bước ${{m.step}}:</b> ${{m.instruction}}`;
            div.onclick = () => {{ currentStep = m.step; animateCurrentStep(); }};
            list.appendChild(div);
          }});
        }}

        function animateCurrentStep() {{
          animProgress = 0;
          function tick() {{
            animProgress += 0.05;
            if (animProgress >= 1) {{
              animProgress = 1;
              renderScene();
              if (isPlaying) {{
                if (currentStep < DATA.moves.length) {{
                  setTimeout(() => {{ currentStep++; animateCurrentStep(); }}, 550);
                }} else {{
                  isPlaying = false;
                  document.getElementById("playBtn").textContent = "▶ Chạy Animation";
                }}
              }}
              return;
            }}
            renderScene();
            requestAnimationFrame(tick);
          }}
          requestAnimationFrame(tick);
        }}

        function nextStep() {{
          if (currentStep === -1) currentStep = 0;
          if (currentStep < DATA.moves.length) {{
            currentStep++;
            animateCurrentStep();
          }}
        }}

        function prevStep() {{
          if (currentStep === -1) currentStep = DATA.moves.length;
          if (currentStep > 1) {{
            currentStep--;
            animProgress = 1;
            renderScene();
          }}
        }}

        function showAllArrows() {{
          isPlaying = false;
          currentStep = -1;
          animProgress = 1;
          renderScene();
        }}

        function togglePlay() {{
          if (isPlaying) {{
            isPlaying = false;
            document.getElementById("playBtn").textContent = "▶ Chạy Animation";
            return;
          }}
          isPlaying = true;
          document.getElementById("playBtn").textContent = "⏸ Tạm dừng";
          if (currentStep <= 0 || currentStep >= DATA.moves.length) currentStep = 1;
          animateCurrentStep();
        }}

        currentStep = DATA.moves.length > 0 ? 1 : 0;
        animateCurrentStep();
      </script>
    </body>
    </html>
    """
    components.html(html, height=540, scrolling=False)