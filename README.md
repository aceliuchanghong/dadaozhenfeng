# 《大道争锋》中式水墨仙侠动画化项目

> **终极目标**：建立一套可复用的**「AI 高精分层原画 + Blender 2.5D/3D 空间动效与光影」**标准化生产流水线与资产库，实现《大道争锋》整本书任意章节片段的高效、统一风格中式水墨动画化。

---

## 一、核心制作理念（经验沉淀）

经过参考片复刻（`ep00`）与目标篇实战（`ep01`）验证，本项目确立了清晰的技术分工：

1. **「文生图画皮，Blender 做骨与光」**
   - **美术层（AI 文生图 + 透明抠图分层）**：负责所有具象国风墨线原画（人物多姿态立绘、飞檐仙阁、金宫、法坛、黑蛟、镂空白玉栏杆、水墨祥云雾带），保证画风高度统一、细节精致，彻底杜绝简陋低模积木感。
   - **空间与动效层（Blender 5.3 EEVEE）**：负责 2.5D 纵深摄像机推拉、细分网格波浪变形（黑蛟蜿蜒游动、人物袍袖迎风微动、化身碎裂）、3D 立体符文阵列与真实投影、无棱角平滑径向/同心/五色光华着色器、紫电惊雷曲线特效以及无缝云雾/暗场空间转场。
2. **「资产滚雪球复用」**
   - 角色按「一人一目录」规范存放，场景与特效按模块归档于 `assets/`；每制作一集只需**复用已有主角与通用特效 + 增量补充本集新角色/新建筑**，支持随时用更精美的原画同名 1:1 热替换升级。
3. **「繁體書法排版規範」**
   - 本地繁體字库目录：`C:\Users\Administrator\project\font_zh_tc`
   - **卷名 / 人物豎牌 / 高光台詞**：`【華康龍門石碑】DFLungMenStd-W9` + `王漢宗中行書繁`（配淡金/墨翠外廓，豎排自動轉換 `︽︾`、`︻︼`）
   - **底部對白字幕**：`37华康正颜楷体W5`（清晰厚重、零缺字）

---

## 二、项目目录结构（面向整本书扩展）

```text
dadaozhenfeng/
├── README.md                          # 项目总览、制作规范与新剧集扩展指南
├── .gitignore                         # 忽略大体积成片视频、参考原片、临时校验帧与 Blender 备份
│
├── assets/                            # 【全书共享资产库】持续积累，跨剧集直接复用
│   ├── 资产库目录.md                   # 全量资产清单与用途索引
│   ├── characters/                    # 角色 2.5D 透明立绘（一人一目录，支持 1:1 热替换）
│   │   ├── zhangyan/                  # 张衍（11 姿态：睁眼/闭眼/开口/抬剑指/侧笑/打坐/正顶视/立姿/背影/剑指/伸手）
│   │   ├── xuanche/                   # 玄澈道人（炼神太上化身）
│   │   ├── luozhan/                   # 罗湛道尊（清沉浑域）
│   │   ├── dawei/                     # 渺玉道尊 / 大潍真人
│   │   ├── chen_jiliang/              # 陈稷梁（溟沧派长老）
│   │   └── lingya/                    # 灵崖上人（玉霄派）
│   ├── environments/                  # 场景与建筑高精 2.5D 分层
│   │   ├── jiaoche_pavilion_hd.png    # 三层黑金飞檐紫幔蛟车仙阁
│   │   ├── jingong_palace_hd.png      # 清沉浑域鎏金金宫
│   │   ├── mingcang_altar_hd.png      # 溟沧驻地三层青石两界法坛
│   │   ├── white_jade_balustrade.png  # 镂空雕花白玉栏杆横条
│   │   └── qingyu_peak.png            # 清玉灵崖水墨青绿孤峰
│   ├── props/                         # 生物与 3D/2.5D 道具
│   │   ├── dragon_side.png            # 侧视墨鳞金环黑蛟
│   │   ├── dragon_vertical.png        # 纵向俯冲巨型黑蛟
│   │   └── shiwen_array.blend         # 12 款 3D 立体青玉水墨蚀文阵列
│   ├── vfx/                           # 通用水墨特效贴图
│   │   └── cloud_wisp_layer.png       # 半透明水墨祥云雾带（流云与无缝云雾转场）
│   ├── textures/                      # 原始矢量与无缝纹理源文件
│   │   ├── shiwen_svgs/               # 12 款蚀文 SVG 源文件
│   │   ├── dragon_scale_tile.png      # 蛟龙墨鳞纹理
│   │   └── ink_wash_lapel.png         # 水墨云纹衣领纹理
│   └── templates/                     # Blender 标准母版
│       └── base_1080p_template.blend  # 1920x1080 / 16:9 / EEVEE Standard 母版工程
│
├── episodes/                          # 【剧集分卷目录】每集独立封装，便于整本书持续扩展
│   ├── ep00_ref_v5c313_yi_jian_sha_wan_jie/   # 基准验证篇：第5卷第313章《愿起一剑杀万劫》
│   │   ├── 原文.md                             # 小说原文节选
│   │   ├── 分镜与拆解.md                        # 16 镜逐镜拆解与美术基准
│   │   ├── build.py                            # 一键组装工程与校验脚本
│   │   └── master.blend                        # Blender 5.3 多镜头总控工程
│   └── ep01_qiong_long_tian_po/               # 实战第一篇：第5-6章《穹隆天破问道来·玄声一震显正宗》
│       ├── 原文.md                             # 小说原文节选
│       ├── 分镜与复用清单.md                    # 繁體 16 镜分镜脚本与资产复用表
│       ├── build.py                            # 一键组装工程与校验脚本
│       └── master.blend                        # Blender 5.3 多镜头总控工程
│
├── scripts/                           # 【通用工具脚本库】跨剧集复用
│   ├── cutout_utils.py                # 通用抠图工具（白底泛洪抠图 / 黑底白玉提纯 / 云雾亮度 Alpha）
│   ├── build_shiwen_3d.py             # SVG 批量转 3D 立体蚀文资产脚本
│   └── prepare_stage4_assets.py       # 建筑/角色风格衍生批处理示例
│
├── reference/                         # 【参考音视频源】（不入 Git）
│   └── 【仙侠动画】《大道争锋》愿起一剑杀万劫 ，无情换作有情天.mp4
│
└── renders/                           # 【成品渲染输出目录】（视频成片不入 Git）
    ├── ep00_ref_v2_1080p.mp4          # 基准验证篇 1080p 30fps 成片
    └── ep01_qiong_long_tian_po_1080p.mp4  # 实战第一篇 1080p 30fps 繁體成片
```

---

## 三、环境依赖与快速命令

### 1. 环境要求
- **Blender 5.3+**（默认路径：`C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`）
- **繁體書法字庫**：`C:\Users\Administrator\project\font_zh_tc`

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

## 四、后续扩展整本书的标准流程（制作新剧集 `ep02_xxx`）

1. **新建剧集目录**：在 `episodes/` 下创建 `ep02_<章节简拼>/`，放入 `原文.md`。
2. **编写分镜与复用盘点**：对照 BGM 情绪节拍拆分 12–18 个核心镜头，列出「可从 `assets/` 直接复用的资产」与「本集需增量补齐的新角色/新场景」，保存为 `分镜与复用清单.md`。
3. **增量生产并入库**：生成本集缺失的高精墨线图，用 `scripts/cutout_utils.py` 抠图后归档到 `assets/characters/` 或 `assets/environments/`，同步登记进 [资产库目录.md](file:///c:/Users/Administrator/project/dadaozhenfeng/assets/资产库目录.md)。
4. **复制组装与渲染**：以 `episodes/ep01_qiong_long_tian_po/build.py` 为模板编写本集 `build.py`，先渲染单帧关键帧校验排版与构图，确认无误后渲染输出至 `renders/ep02_xxx_1080p.mp4`。
