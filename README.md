# CoinDozer · 3D 推币机

一个**单文件、双击就能玩**的 3D 推币机：Three.js 渲染 + Cannon.js 物理，两个库全部内联，币面、招牌、光晕、AO 全在运行时用 Canvas 画出来，**零外部依赖、离线可跑**。同一份网页还能打成飞牛 fnOS 的 `.fpk`，装到 NAS 上从应用中心打开。

> 起点是 [M9L6/CoinDozer](https://github.com/M9L6/CoinDozer) 这个 2017 年的 three.js r89dev demo —— 原仓库的 requirejs/webpack 构建链是坏的、唯一贴图 `coin.png` 其实是张白底五角星贴纸，所以这里不是"打包原项目"，而是按原玩法重写成了一个自包含网页。

![桌面效果](docs/screenshot-desktop.png)

## 玩法

- **点击台面任意位置投币**（钱包 −1），币从空中落到落点
- **推板往返**把币往台沿推；越过前沿、落在中间收获口的算**收获**（钱包 +1）
- 掉进两侧回收槽的算**损耗**，不回钱包
- 台面纵深 11.4、推板行程 4.5（1.0 → 5.5），**一次能推得更远、铺更多币**
- 开局台面中央有一座**「田」字形金币塔**：4 摞、每摞 15 枚，四摞紧密并排 —— 推着推着塔会被挤塌，塌下来的币会涌向台沿
- 钱包归零、且 12 秒内没有任何收获 → 结算面板，可重开
- 初始钱包 60 枚，台面 96 枚币，台面上限 150 枚

![移动端效果](docs/screenshot-mobile.png)

## 目录

```
CoinDozer-build/          可编辑源（所有 HTML/CSS/JS 都在这一个模板里）
├── template.html         源模板，用 {{THREE}} / {{CANNON}} 占位内联库
├── build.mjs             构建：把库内联进模板，输出 ../CoinDozer-推币机.html
└── libs/                 three.min.js、cannon.min.js（r89 时代的稳定版）

CoinDozer-fpk/            飞牛 fnOS 应用工程
├── coindozer/            manifest + cmd 生命周期脚本 + config + app/
│   └── app/
│       ├── www/          单文件网页（构建产物，不入库，打包时自动同步）
│       ├── server/       Python 标准库静态服务（只读，默认 3877 端口）
│       └── ui/config     桌面入口：iframe + 端口
├── build_fpk.py          按官方 fpk 同构结构手工打包（app.tgz + manifest，checksum = app.tgz 的 MD5）
└── README.md             装包 / 改端口 / 签名说明
```

## 构建

需要 Node ≥ 18（只有构建用到，运行不需要任何环境）；打 fpk 另需 Python 3。

```bash
cd CoinDozer-build
node build.mjs                  # 产出 ../CoinDozer-推币机.html（约 1.8 MB）

cd ../CoinDozer-fpk
python build_fpk.py             # 先自动同步 index.html，再产出 dist/coindozer-<version>.fpk
```

版本号只写在两处：`CoinDozer-fpk/coindozer/manifest` 的 `version`，和 `CoinDozer-build/template.html` 顶栏的 `vX.Y.Z` 字样（给玩家看）。打包脚本从 manifest 读版本号命名产物。

## 发版

**全流程在本地跑，不依赖 GitHub Actions**（tag 触发的工作流已删掉，避免 CI 失败刷屏）。一条命令：

```powershell
.\tools\release.ps1              # 构建 html + 打 fpk + 提交 + 推 tag + 上传 Release 附件 + 只留最新 3 个版本
.\tools\release.ps1 -SkipBuild   # 用现有产物，只推 git 和附件
.\tools\release.ps1 -SkipGit     # 只重建并刷新 Release 附件
```

脚本从 `manifest` 的 `version` / `changelog` 取版本号和 Release 说明，GitHub token 从 Windows 凭据管理器（`git:https://github.com`）读，不落盘。

## 安装到飞牛 fnOS

应用中心 → 手动安装 fpk → 选 Release 里的 `coindozer-<version>.fpk`。桌面上会出现「CoinDozer 推币机」图标，点开是在应用中心窗口里跑的游戏；升级直接装更高版本号的新包，配置保留。

安装包目前**未签名**（fnOS 官方打包工具需要开发者证书，而 `fnpack 1.3.3` 的 Windows 版在压缩收尾的 fsync 上还有兼容问题），个人 NAS 手动安装一般可用；上架应用市场才需要走官方签名。

## 实现上的几个坑（写下来备查）

- **`file://` 下不能用外链纹理**：跨域纹理会污染 canvas 被 WebGL 拒收，所以币面图案用 Canvas 现场画成 `DataTexture`，库全部内联。
- **推板顶上的币会卡死**：币被抛到推板顶面后，推板缩回时它跟着一起缩，停在后上方再也掉不下来。修法是推板后上方加一道看不见的**空气墙**（静态碰撞盒），推板缩回时把板顶的币挡住，推板从币下面抽走，币就从板的前沿自然滑回台面。
- **金币塔要立得住**：15 个圆柱叠在 Cannon 里很容易自己散架，给币加了单独的币-币接触材质（摩擦 0.52）并把 solver 迭代提到 18；塔心还必须落在推板行程之外（推板 max 5.5，塔心 z=7.6，中间留 1.0 的缓冲带），否则第一下就被推平、几十枚币直接涌进收获口。
- **加长台面要配套改一圈数**：台面物理盒、两侧围栏、托盘、地面光池、相机目标点和取景包围盒都是同一套 z 坐标，只改 `CFG.bed.z2` 会让托盘错位、围栏短一截。
- **相机取景**用投影包围盒 + 阻尼迭代（8 个角点投到 NDC 求 bbox，分轴收敛），比按理论尺寸估算稳得多；竖屏（宽高比 < 0.9）时自动抬高机位，否则加长后的台面在手机里又扁又小。

## 调试开关

URL 上加参数即可：

- `?debug=1` 右下角显示 fps / 币数 / 钱包 / 收获 / 卡在推板顶的币数 / 相机距离 / 解析度 / 推板位置
- `?auto=1` 每 0.7 秒自动在台面前段投一枚币，用来看整体经济性
- `?platedrop=1` 每 0.9 秒故意往推板顶上丢一枚币，用来验证空气墙能把币赶下来

## 版本记录

- **v1.2.0** — 台面加长（纵深 8.9 → 11.4），推板行程跟着加长（3.45 → 4.5，速度 1.5 → 1.6）；台面铺币 79 → 96 枚、上限提到 150 枚；推板与金币塔之间留出 1.0 的缓冲带，塔被推塌时不会一下把几十枚币涌进收获口；托盘/围栏/相机/光池随之拉长，竖屏机位抬高。
- **v1.1.1** — 推板顶上不再会卡住币（推板后方加空气墙，缩回时把板顶的币挡下来）。
- **v1.1.0** — 开局台面中央加「田」字形金币塔（4 摞 × 15 枚）；推板行程收到 4.45、散币重排、台面 79 枚；顶栏显示版本号。
- **v1.0.0** — 首个版本：投币、推板、计分 HUD、音效、结算面板、移动端适配。

## 许可

MIT，见 [LICENSE](LICENSE)。
