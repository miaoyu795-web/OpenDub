# OpenDub · Windows 离线中文配音台

把本地英文 MP4 转成普通话配音视频。可切换原声和中文、逐句回听，导出 MP4、WAV 和双语 SRT。语音识别、翻译和合成都在本机完成。

![OpenDub 配音界面](OpenDub/examples/interface.jpg)

## 在 Windows 上使用

1. [下载源码 ZIP](https://github.com/miaoyu795-web/OpenDub/archive/refs/heads/main.zip)，全部解压到可写目录。建议使用简短英文路径，至少预留 4 GB。
2. 首次使用时保持联网，打开 `OpenDub` 文件夹，双击 `Start.cmd` 安装运行环境和模型。浏览器打开后，点击「载入示例」试用。
3. 安装完成后，即使断网也可以双击外层的 **启动离线配音.cmd**。它只检查本地文件，不下载资源。若模型缺失或损坏，请联网重新运行 `OpenDub/Start.cmd`。
4. 使用期间保留命令窗口。退出前先下载成品，再在命令窗口按 Ctrl+C。关闭浏览器标签页不会结束服务。

网页由本机 Python 服务提供。直接打开 HTML 文件或使用 GitHub Pages 无法运行配音引擎。源码包不包含模型、Python 环境或私人视频。

只处理已获得素材及声音使用授权的内容，分享时请注明 AI 配音。更多用法、局限、模型来源和许可见[详细说明](OpenDub/README.md)及 [MIT 许可证](OpenDub/LICENSE)。
