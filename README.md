# 《大道争锋》中式水墨仙侠动画化项目

> **终极目标**：建立一套可复用的**「AI 高精分层原画 + Blender 2.5D/3D 空间动效与光影」**标准化生产流水线与资产库，实现《大道争锋》整本书任意章节片段的高效、统一风格中式水墨动画化。

---

## 一、项目现状与技术方案

目前已完成核心流水线搭建、首批水墨资产库积累，以及两集 1080p 样片（`ep00` 基准验证篇、`ep01` 实战第一篇），整体采用以下分工：

1. **「文生图画皮，Blender 做骨与光」**
   - **美术层（AI 文生图 + 透明抠图分层）**：负责所有具象国风墨线原画（人物多姿态立绘、飞檐仙阁、金宫、法坛、黑蛟、镂空白玉栏杆、水墨祥云雾带），保证画风高度统一、细节精致，彻底杜绝简陋低模积木感。
   - **空间与动效层（Blender 5.3 EEVEE）**：负责 2.5D 纵深摄像机推拉、细分网格波浪变形（黑蛟蜿蜒游动、人物袍袖迎风微动、化身碎裂）、3D 立体符文阵列与真实投影、无棱角平滑径向/同心/五色光华着色器、紫电惊雷曲线特效以及无缝云雾/暗场空间转场。
2. **「资产滚雪球复用」**
   - 角色按「一人一目录」规范存放，场景与特效按模块归档于 `assets/`；每制作一集只需**复用已有主角与通用特效 + 增量补充本集新角色/新建筑**，支持随时用更精美的原画同名 1:1 热替换升级。
3. **「繁體書法排版規範」**
   - 本地繁體字库目录：`../font_zh_tc`
   - **卷名 / 人物豎牌 / 高光台詞**：`【華康龍門石碑】DFLungMenStd-W9` + `王漢宗中行書繁`（配淡金/墨翠外廓，豎排自動轉換 `︽︾`、`︻︼`）
   - **底部對白字幕**：`37华康正颜楷体W5`（清晰厚重、零缺字）

---

## 二、项目目录结构（面向整本书扩展）

```text
dadaozhenfeng/
├── docs/
│   └── 制作规范与提示词手册.md          # 【核心SOP】六步制作流程（含分镜必审闸门）+ 统一画风文生图提示词模板
│
├── assets/                            # 【全书共享资产库】持续积累，跨剧集直接复用
│   ├── 资产库目录.md                   # 全量资产清单与用途索引
│   ├── full-books/                    # 全书原文检索库（本地存放 大道争锋.txt）
│   ├── characters/                    # 角色 2.5D 透明立绘（一人一目录，支持 1:1 热替换）
│   │   ├── 角色档案与考据.md           # 全文检索核对后的角色年纪、外貌、服饰档案与纠偏记录
│   │   ├── zhangyan/                  # 张衍（11 姿态）
│   │   ├── xuanche/                   # 玄澈道人
│   │   ├── luozhan/                   # 罗湛道尊
│   │   ├── dawei/                     # 渺玉道尊 / 大潍真人
│   │   ├── chen_jiliang/              # 陈稷梁
│   │   └── lingya/                    # 灵崖上人
│   ├── environments/                  # 场景与建筑高精 2.5D 分层（仙阁、金宫、法坛、白玉栏杆、孤峰）
│   ├── props/                         # 生物与 3D/2.5D 道具（黑蛟、3D 立体蚀文阵）
│   ├── vfx/                           # 通用水墨特效贴图（祥云雾带）
│   ├── textures/                      # 原始矢量与无缝纹理源文件（蚀文 SVG 等）
│   └── templates/                     # Blender 1080p 标准母版
│
├── episodes/                          # 【剧集分卷目录】每集独立封装，便于整本书持续扩展
│   ├── ep00_ref_v5c313_yi_jian_sha_wan_jie/   # 第5卷第313章《愿起一剑杀万劫》
│   └── ep01_qiong_long_tian_po/               # 第5-6章《穹隆天破问道来·玄声一震显正宗》
│
├── scripts/                           # 【通用工具脚本库】跨剧集复用
│   ├── new_episode.py                 # 一键初始化新剧集目录与【待确认分镜脚本】模板
│   ├── search_character_lore.py       # 全文角色外貌/年纪/服饰快速检索考据工具
│   ├── cutout_utils.py                # 通用抠图工具（白底泛洪 / 黑底白玉 / 云雾 Alpha）
│   └── build_shiwen_3d.py             # SVG 批量转 3D 立体蚀文资产脚本
│
└── renders/                           # 【成品渲染输出目录】
    ├── ep00_ref_v2_1080p.mp4
    └── ep01_qiong_long_tian_po_1080p.mp4
```

---

## 三、环境依赖与快速命令

### 1. 环境要求
- **Blender 5.3+**（默认路径：`C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`）
- **繁體書法字庫**：`../font_zh_tc`

### 2. 常用命令（PowerShell）

**① 新原画一键抠图入库（白底人物 / 黑底白玉栏杆 / 黑底水墨云雾）**
```powershell
$blender = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"

# 白底人物/建筑泛洪抠图（自动保留人物白肤与白衣）
& $blender --background --python scripts\cutout_utils.py -- white input_raw.jpg assets\characters\new_char\bust.png

# 黑底白玉建筑提取
& $blender --background --python scripts\cutout_utils.py -- black balustrade_raw.jpg assets\environments\balustrade.png

# 黑底水墨云雾提取平滑 Alpha
& $blender --background --python scripts\cutout_utils.py -- cloud cloud_raw.jpg assets\vfx\cloud_layer.png
```

**② 重新组装某集 Blender 总控工程（含关键帧预览）**
```powershell
& $blender --background --python episodes\ep01_qiong_long_tian_po\build.py
```

**③ 后台一键全量渲染 1920×1080 / 30fps 成片（自动混入背景音乐）**
```powershell
& $blender --background episodes\ep01_qiong_long_tian_po\master.blend -S EDIT_MASTER -a
```

---

## 四、后续扩展整本书的标准六步流程（制作新剧集 `ep02_xxx`）

完整规范与中英文统一画风提示词模板详见 **[docs/制作规范与提示词手册.md](docs/制作规范与提示词手册.md)**，核心步骤如下：

1. **一键建集**：运行 `python scripts/new_episode.py ep02_<简拼> "第X章 章节名"`，并将小说片段贴入 `原文.md`。
2. **全文考据角色**：运行 `python scripts/search_character_lore.py 角色A 角色B ...`，从 `assets/full-books/大道争锋.txt` 核对所有出场人物的真实年纪、须发、体型与衣着颜色，登记至 [assets/characters/角色档案与考据.md](assets/characters/角色档案与考据.md)。
3. **⚠️ 编写详细分镜并交用户审核（强制闸门）**：填写 `分镜脚本_待确认.md`（写清角色考据、逐镜画面构图、运镜转场、繁體字幕与资产复用清单），**必须先交由用户审阅修改并明确确认后，才允许进入生图和渲染阶段！**
4. **增量生图与抠图入库**：仅按 [制作规范与提示词手册.md](docs/制作规范与提示词手册.md) 中的统一 Prompt 模板生成本集缺失资产，用 `scripts/cutout_utils.py` 抠图入库。
5. **工程组装与单帧 QA**：编写本集 `build.py`，先渲染每镜单帧预览图核对构图与繁體字幕。
6. **全量渲染导出**：无误后后台渲染 1080p 30fps 成片至 `renders/ep02_xxx_1080p.mp4`。
