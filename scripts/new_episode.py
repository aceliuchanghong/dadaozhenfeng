"""
Episode Scaffolding Generator for 《大道争锋》 Full-Novel Animation Pipeline.
Creates a clean episode folder under `episodes/` with:
  - 原文.md
  - 分镜脚本_待确认.md  (Mandatory User Review Gate before image generation or rendering!)
  - build.py            (Starter Blender 5.3 1080p 30fps TC-calligraphy build script)

Usage:
  python scripts/new_episode.py ep02_chapter_slug "第X章 章节名"
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EPISODES_DIR = os.path.join(ROOT, "episodes")

STORYBOARD_TEMPLATE = """# {ep_id} · {title} — 分镜脚本与资产复用清单

> **状态**：`【待用户审核确认】`
> **铁律**：请先审阅下方角色考据、逐镜画面、运镜转场与繁體字幕。**用户确认/修改定稿前，严禁开始增量生图与 Blender 渲染！**

- **成片规格**：1920×1080（16:9）/ 30fps
- **配乐方案**：（请填写 BGM 路径与关键情绪节拍点）
- **繁體書法字體**：`【華康龍門石碑】` + `王漢宗中行書繁`（标题/名号），`37华康正颜楷体W5`（字幕）

---

## 1. 出场角色全文考据与资产复用核对
> 先运行 `python scripts/search_character_lore.py <角色名...>` 核对外貌、年纪、服饰，再填写下表：

| 角色名 | 全文外貌/年纪/服饰考据 | 资产库状态 | 本集处理方式 |
| :--- | :--- | :--- | :--- |
| 張衍 | 玄袍年轻道人、高束黑冠绿纹、眉心翠点 | 已有 11 姿态 (`assets/characters/zhangyan/`) | 直接复用 |
| （待补） | （来自 `大道争锋.txt` 原文依据） | 缺失 / 已有 | 需按统一 Prompt 模板生成 / 复用 |

---

## 2. 场景与道具资产复用核对

| 场景/道具 | 资产库状态 | 本集处理方式 |
| :--- | :--- | :--- |
| 水墨祥云雾带 | 已有 (`assets/vfx/cloud_wisp_layer.png`) | 直接复用 |
| （待补） | 缺失 / 已有 | 增量生成 / 复用 |

---

## 3. 逐镜分镜表（请用户重点核对画面构图、动作与繁體字幕）

| 镜号 | 时间 | 画面内容、构图与人物姿态 | 运镜与转场 | 繁體書法 / 底部字幕 |
| :--- | :--- | :--- | :--- | :--- |
| **S01** | 00:00-00:03.5 | （填写开场远景氛围镜头） | 缓推 | 左下角落款 |
| **S02** | 00:03.5-00:07.0 | （蓝天流云 + 繁體竖排卷名） | 云层缓动 | `︽大道爭鋒︾` / `{title}` |
| **S03** | ... | ... | ... | ... |

---

## 4. 用户审核意见区
- [ ] 角色年纪与外貌描写符合原著
- [ ] 镜头节奏、转场与情绪高潮满意
- [ ] 繁體字幕无错别字与剧透偏差
- **修改意见**：（确认无误后回复“分镜确认，可以开始生图/制作”）
"""

BUILD_STARTER = '''"""
{ep_id} · {title} — Blender 5.3 Master Scene Builder (1920x1080 16:9, 30fps)
Tip: Copy helper functions from `episodes/ep01_qiong_long_tian_po/build.py` after storyboard is approved.
"""
import os
import bpy

ROOT = r"c:\\Users\\Administrator\\project\\dadaozhenfeng"
ASSETS = os.path.join(ROOT, "assets")
RENDERS_DIR = os.path.join(ROOT, "renders")
EP_DIR = os.path.dirname(os.path.abspath(__file__))

OUT_BLEND = os.path.join(EP_DIR, "master.blend")
OUT_MP4 = os.path.join(RENDERS_DIR, "{ep_id}_1080p.mp4")

if __name__ == "__main__":
    print("Ready to build {ep_id}. Complete storyboard approval first!")
'''


def main():
    parser = argparse.ArgumentParser(description="Initialize a new 《大道争锋》 episode directory.")
    parser.add_argument("ep_id", help="Episode folder name, e.g. ep02_donglai_jian_ming")
    parser.add_argument("title", help="Episode title, e.g. 第十章 剑鸣东莱")
    args = parser.parse_args()

    ep_dir = os.path.join(EPISODES_DIR, args.ep_id)
    if os.path.exists(ep_dir):
        print(f"Episode already exists: {ep_dir}")
        sys.exit(1)

    os.makedirs(ep_dir, exist_ok=True)
    with open(os.path.join(ep_dir, "原文.md"), "w", encoding="utf-8") as f:
        f.write(f"# {args.title}\n\n（请在此粘贴本集对应的小说原文片段）\n")
    with open(os.path.join(ep_dir, "分镜脚本_待确认.md"), "w", encoding="utf-8") as f:
        f.write(STORYBOARD_TEMPLATE.format(ep_id=args.ep_id, title=args.title))
    with open(os.path.join(ep_dir, "build.py"), "w", encoding="utf-8") as f:
        f.write(BUILD_STARTER.format(ep_id=args.ep_id, title=args.title))

    print(f"Created new episode scaffold at: {ep_dir}")
    print("Next steps:")
    print("  1. Paste novel excerpt into 原文.md")
    print("  2. Run `python scripts/search_character_lore.py <角色名...>` to verify character appearances")
    print("  3. Fill 分镜脚本_待确认.md and get USER APPROVAL before generating images or rendering!")


if __name__ == "__main__":
    main()
