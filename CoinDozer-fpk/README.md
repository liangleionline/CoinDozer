# CoinDozer 飞牛 fnOS 应用包（fpk）

当前版本 **v1.3.4**。升级安装直接覆盖即可（fnOS 按 `manifest` 里的 `appname` + `version` 判定为同一应用的升级包，应用数据保留）。

## 版本记录

- **v1.3.4** — 修 2 倍速后的卡顿：solver 迭代 28→20、币的网格同步改为每帧一次、每帧最多补 4 步、pixelRatio 封顶 1.6、阴影贴图 512；经济性不变（投 86 收 49、损耗 6）。
- **v1.3.3** — 整机时间倍速 2 倍（`CFG.timeScale=2`）：推板往复、币被顶出去、翻下台沿、掉进托盘全部快一倍；固定步长累加器实现，物理参数与平衡不变。60 秒实测投 86 收 48、损耗 3。

- **v1.3.2** — 修掉 v1.3.1 引入的穿模：给币开刚体休眠后，睡着的刚体不参与窄相位碰撞，推板（kinematic）会从币上穿过去、推不动币，币与币也会互相插进去叠成一坨。现已关闭 world 与币的 allowSleep，改靠阻尼 + 28 次迭代 + 翘币回正压住抖动；60 秒实测投 86 收 49、损耗 8。
- **v1.3.1** — 硬币手感与质感重做：solver 迭代 18→28、容差 0.001、台面摩擦 0.12→0.30、币-币接触摩擦 0.45 且完全不弹；币刚体质量 1→1.6、圆柱 12→16 段、阻尼 0.06/0.42；新增「翘币回正」，静止但明显翘着的币几帧内自己躺平，台面不再出现立在边上或斜插在币堆里的币；推边加软缓冲，塔落脚区外沿 0.5 内推力渐变；币面改为金属材质（metalness 0.82、roughness 0.40）配程序生成环境反射，去塑料高光；散币播种贴台面、投币落点压低，开局不砸塔。
- **v1.3.0** — 推板行程减半（4.5 → 2.25，2.3 → 4.55），推板后面让出来的空间全成了落币区，台沿前段能攒一大片币；金币塔后移（z 7.6 → 6.9）并改矮（每摞 15 → 10 枚，共 40 枚），离推板更近、更容易被挤塌；台面散币重排并压厚到 84 枚、上限 170；收获口从 ±3.2 放宽到 ±3.9，翻下来的币更多算收获；新增「推边」机制（推板到最前时台面前段往前赶 0.5 秒、推力按纵深渐强、跳过塔的落脚区），让推板够不到的前段币也能一点点翻下台沿。
- **v1.2.0** — 台面加长（纵深 8.9 → 11.4），推板行程跟着加长（1.0 → 5.5）并稍微提速；台面铺币 79 → 96 枚、上限 150 枚；推板与金币塔之间留出 1.0 的缓冲带，塔被推塌时不会一下把几十枚币涌进收获口；托盘、围栏、相机取景随之拉长，竖屏自动抬高机位。
- **v1.1.1** — 修掉落硬币卡在推板顶上再也掉不下来的问题：推板后方加了一道看不见的空气墙，推板缩回时把落在板顶的硬币挡住，推板从下面抽走，硬币自然滑落回台面。
- **v1.1.0** — 开局在台面中央新增一座「田」字形金币塔：4 摞、每摞 15 枚，四摞紧密并排。为让塔立住并活下来，推板行程上限从 5.0 收到 4.45、塔心定在 z=6.0，散币重排为推板后方 7 枚 + 台面前段两侧各 6 枚（共 79 枚金币），标题栏显示版本号。
- **v1.0.0** — 首个版本：3D 推币机，投币、推板、计分 HUD、音效与结算面板。

## 安装

飞牛 fnOS → 应用中心 → 手动安装 fpk → 选择 `coindozer-1.3.4.fpk`。
安装完成后桌面会出现「CoinDozer 推币机」图标，点开是在应用中心窗口里运行的 3D 推币机（iframe 入口）。已装过旧版的话直接装这个包就是升级。

应用类型是「原生 + 自带静态服务」：安装时把网页放到应用目录，启动时用系统自带 `python3` 起一个只读静态 HTTP 服务（默认端口 3877），进程由应用中心托管（启动/停止/状态检查都在 `cmd/main` 里）。

## 包内容

```
fpk (gzip tar)
├── manifest                 # appname/version/端口/桌面入口等
├── app.tgz                  # 解包后即应用可执行目录 TRIM_APPDEST
│   ├── www/index.html       # 单文件游戏（内联 three.js + cannon，离线可跑）
│   ├── server/server.py     # 标准库静态服务
│   ├── ui/config            # 桌面入口：iframe + 3877
│   └── ui/images/icon_*.png # 桌面图标 64/256
├── cmd/                     # main + install/uninstall/upgrade/config 生命周期脚本
├── config/{privilege,resource}
├── ICON.PNG, ICON_256.PNG
```

`manifest` 里的 `checksum` 是 `app.tgz` 的 MD5（安装时会校验）。

## 重新打包

```powershell
# 只改 app/www/index.html 或 server/server.py 后重打
python .\build_fpk.py      # 输出 dist/coindozer-<version>.fpk
```

改端口要同时改两处：`coindozer/manifest` 的 `service_port` 和 `coindozer/app/ui/config` 里的 `port`，两者必须一致（`cmd/main` 通过 `TRIM_SERVICE_PORT` 拿到端口，改 manifest 即可，ui/config 只是入口跳转地址）。

## 关于签名

官方 `fnpack build` 默认要求开发者证书（`fnpack cert import -key … -crt …`，证书在 developer.fnnas.com 注册开发者后获取），没有证书会直接报 `Developer certificate is not configured`。
本包是用 `build_fpk.py` 按官方包的同构结构手工打包的（结构对照过社区真实 fpk，`checksum` 算法也已核对），**未签名**：
- 个人 NAS 手动安装通常可用；
- 若 fnOS 拒绝安装未签名包，或你要上架应用市场，就用官方工具签一次：
  ```powershell
  .\tools\fnpack.exe cert import -key .\developer.key -crt .\developer.crt
  .\tools\fnpack.exe build --directory .\coindozer
  ```
  （`fnpack 1.3.3` 的 Windows 版在压缩末尾有个 fsync 的 Windows 兼容问题，会报 `Access is denied`，签名版建议换 Linux/macOS 机器执行。）
