# OpenDub · Windows 离线中文配音台

把本地英文 MP4 转成普通话配音视频。可切换原声和中文、逐句回听，导出 MP4、WAV 和双语 SRT。语音识别、翻译和合成都在本机完成。

## 0.2 新功能

- 中文人声可在 0～2 倍之间实时调整。双击旋钮恢复 1 倍，按原片每句对白的电平匹配。下载 MP4 或 WAV 时采用当前设置。
- 单人解说可锁定音色。安装增强模型后，还能按声纹匹配多人对白，结合上下文、场景提示和 110 条口语提示离线翻译。

![OpenDub 早期版本界面示例](OpenDub/examples/interface.jpg)

## 在 Windows 上使用

1. [下载源码 ZIP](https://github.com/miaoyu795-web/OpenDub/archive/refs/heads/main.zip)，全部解压到可写目录。建议使用简短英文路径，至少预留 4 GB。
2. 首次使用时保持联网，打开 `OpenDub` 文件夹，双击 `Start.cmd` 安装运行环境和模型。浏览器打开后，点击「载入示例」试用。
3. 如需声纹匹配和 Qwen 语境翻译，先按 Ctrl+C 退出服务，再联网双击 `OpenDub/Enhance.cmd`。额外下载约 2.56 GB，需支持 Windows x64 Vulkan 版 llama.cpp。
4. 安装后双击外层的 **启动离线配音.cmd** 即可断网使用。基础模型缺失时重新运行 `Start.cmd`，增强模型缺失时重新运行 `Enhance.cmd`。
5. 使用期间保留命令窗口。退出前先下载成品，再在命令窗口按 Ctrl+C。关闭浏览器标签页不会结束服务。

网页由本机 Python 服务提供。直接打开 HTML 文件或使用 GitHub Pages 无法运行配音引擎。源码包不包含模型、Python 环境或私人视频。

只处理已获得素材及声音使用授权的内容，分享时请注明 AI 配音。更多用法、局限、模型来源和许可见[详细说明](OpenDub/README.md)及 [MIT 许可证](OpenDub/LICENSE)。
