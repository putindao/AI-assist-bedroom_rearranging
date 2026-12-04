import matplotlib.pyplot as plt
import matplotlib.patches as patches

FURNITURE_COLORS = {
    "bed":        {"bg": "#C7D2FE", "border": "#4338CA", "name": "Giường"},
    "desk":       {"bg": "#A7F3D0", "border": "#047857", "name": "Bàn làm việc"},
    "wardrobe":   {"bg": "#FDE68A", "border": "#B45309", "name": "Tủ áo"},
    "chair":      {"bg": "#DDD6FE", "border": "#6D28D9", "name": "Ghế"},
    "nightstand": {"bg": "#FED7AA", "border": "#C2410C", "name": "Tab đầu giường"},
    "bookshelf":  {"bg": "#FBCFE8", "border": "#BE185D", "name": "Kệ sách"},
    "shoerack":   {"bg": "#E5E7EB", "border": "#374151", "name": "Kệ giày"},
    "toilet":     {"bg": "#CFFAFE", "border": "#0E7490", "name": "Toilet"},
    "door":       {"bg": "#FCA5A5", "border": "#B91C1C", "name": "Cửa chính"},
    "window":     {"bg": "#BAE6FD", "border": "#0284C7", "name": "Cửa sổ"},
    "other":      {"bg": "#E2E8F0", "border": "#475569", "name": "Đồ vật"}
}


def draw_2d_room(room_w, room_l, items, title, subtitle=""):
    """Vẽ mặt bằng 2D nhìn từ trên xuống (Top-down Floorplan)."""
    fig, ax = plt.subplots(figsize=(5.5, 5.5))

    # Tường bao dày 15cm & nền sàn
    wall_bg = patches.Rectangle((-0.15, -0.15), room_w + 0.3, room_l + 0.3, facecolor="#334155", edgecolor="none")
    floor_bg = patches.Rectangle((0, 0), room_w, room_l, facecolor="#F8FAFC", edgecolor="none")
    ax.add_patch(wall_bg)
    ax.add_patch(floor_bg)
    ax.grid(color="#CBD5E1", linestyle=":", linewidth=0.6, alpha=0.8)

    for it in items:
        cat = str(it.get("category", "other")).lower()
        c_info = FURNITURE_COLORS.get(cat, FURNITURE_COLORS["other"])
        x, y, w, h = float(it["x"]), float(it["y"]), float(it["w"]), float(it["h"])
        label = it.get("name", c_info["name"])

        if cat == "door":
            door_rect = patches.Rectangle((x, y), w, h, facecolor=c_info["bg"], edgecolor=c_info["border"], linewidth=2)
            ax.add_patch(door_rect)
            arc = patches.Arc((x, y), w * 2, w * 2, angle=0, theta1=0, theta2=90,
                              color=c_info["border"], linestyle="--", linewidth=1.4)
            ax.add_patch(arc)
            ax.text(x + w / 2, y + h + 0.15, "Cửa", fontsize=8, fontweight="bold", ha="center", color="#991B1B")

        elif cat == "window":
            win_rect = patches.Rectangle((x, y), w, h, facecolor=c_info["bg"], edgecolor=c_info["border"], linewidth=2)
            ax.add_patch(win_rect)
            ax.text(x + w / 2, y + h / 2, "Cửa sổ", fontsize=7.5, fontweight="bold", ha="center", va="center", color="#0369A1")

        else:
            rect = patches.Rectangle((x, y), w, h, facecolor=c_info["bg"], edgecolor=c_info["border"], linewidth=1.8, alpha=0.9)
            ax.add_patch(rect)
            ax.text(x + w / 2, y + h / 2, f"{label}\n({w}x{h}m)",
                    fontsize=8, fontweight="bold", ha="center", va="center", wrap=True, color="#0F172A")

    ax.set_xlim(-0.4, room_w + 0.4)
    ax.set_ylim(-0.4, room_l + 0.4)
    ax.set_aspect("equal")
    ax.set_xlabel("Chiều rộng (m)", fontsize=9)
    ax.set_ylabel("Chiều dài (m)", fontsize=9)
    full_title = f"{title}\n{subtitle}" if subtitle else title
    ax.set_title(full_title, fontsize=10.5, fontweight="bold", pad=10)
    plt.tight_layout()
    return fig