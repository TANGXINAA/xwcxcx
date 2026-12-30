# 下午茶小程序

带 3D 摇骰动画的联机小游戏。

## 直接玩（推荐）

到仓库的 **Releases** 页面下载最新版的 `下午茶小程序.exe`，双击即可运行，无需安装 Python 或其他依赖。exe 已内置图片、皮肤、6 段摇骰音效和 cpolar 客户端。

## 从源码运行

需要 Python 3.10 及以上版本：

```bash
pip install -r requirements.txt
python 下午茶小程序.py
```

图片、皮肤和 `sounds/dice_1.wav`～`dice_6.wav` 都随仓库提供。

**联机建房**：源码运行需要额外把 `cpolar.exe` 放在项目根目录（可在 cpolar 官网下载 Windows 客户端）；仅加入他人房间不需要 cpolar。

## 摇骰音效

「设置 → 个人偏好 → 摇骰音效」里可以：

- 试听 6 段实录音效；
- 选择固定某一段（默认固定 1 号），或选「随机」（每次摇骰随机一段，且不会连续两次相同）；
- 勾选静音。

选择保存在 `data/config.json` 的 `dice_sound` / `dice_sound_muted` 字段，重启后保留。

## 数据说明

`data/` 目录保存本机昵称、cpolar 令牌和战绩记录，已被 `.gitignore` 排除，不会上传到仓库，分享程序时也不要一并发送。
