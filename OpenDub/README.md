# OpenDub · 中文配音台

**0.1 预览版**　打开本地英文 MP4，分段生成普通话配音。第一段就绪后可开始观看，后续片段在后台生成。可以切回英文、逐句试听和导出。

![本地配音台](examples/interface.jpg)

## Windows 快速开始

1. 将压缩包完整解压到普通可写目录，例如 D 盘里的 OpenDub。为兼容第三方模型库，优先用简短英文路径，避免逗号。请勿直接在压缩包内运行。
2. 双击 **Start.cmd**。保留黑色启动窗口。首次运行下载 uv、Python 3.12（如需）、依赖和约 354 MB 的模型资源。请预留至少 4 GB 空间，另加视频处理空间。无需付费 API 或管理员权限。首次下载需能访问 PyPI、GitHub、Hugging Face 和 Argos。以后使用已缓存资源。
3. 默认浏览器应自动打开。若没有，请将窗口中以 127.0.0.1 开头的完整本机网址复制到 Chrome 或 Edge。不要将此地址分享给别人。
4. 点 **载入示例**。内置示例是专为试用制作的双人合成英文对白，可用于本项目的配音测试。阅读并勾选声音使用确认，点 **生成中文配音**。首段准备好后自动播放。如果浏览器拦截自动播放，点一次播放键。
5. 点击 **原声** 或 **中文** 比较效果，点击台词回听。处理完成后可下载 MP4、立体声 WAV、UTF-8 双语 SRT。MP4 不烧录字幕，需要字幕时一起保存并改成相同的主文件名。
6. 试自己的短片时，选择 **打开视频**。建议先用 15–60 秒、对白清楚且不重叠的 H.264/AAC MP4。可导入英文 SRT 来替代自动识别。每条字幕的中文译文另起一行即可使用自定义译文。可编辑导出的双语字幕，再导入重做。

**保存后再切换任务或退出。** 重新生成将清理上一个任务的临时输出。关闭网页不会自动结束服务。请回到启动窗口按 Ctrl+C 退出。异常终止可能留下系统临时目录中的 OpenDub- 文件夹，内含素材副本。脚本不修改原片。

## RTX 4060 与其他 NVIDIA 显卡

自动识别时会在子进程中试跑 CUDA。可用时界面显示「英语识别 · CUDA」，无法通过探测则采用 CPU。字幕模式会跳过识别。分离、翻译和音色生成目前在 CPU 上运行。

首次试用只需 Start.cmd。如果识别仍为 CPU 且希望启用加速，先正常退出，再运行 **Enable-NVIDIA.cmd**。它会在项目环境内安装 NVIDIA 的 CUDA 12 运行库、cuBLAS 和 cuDNN 9，下载量较大，建议额外预留 5 GB，完成后重新打开 Start.cmd。需兼容的 NVIDIA 驱动。若要强制使用 CPU，在命令提示符设置 OPENDUB_CPU=1 再启动。此版本在 Linux CPU 和 Chrome 测试环境中验证过，尚未在 Windows 电脑或 RTX 4060 上实测。

## 效果与限制

- 每句话都直接使用该句英文人声作为 ZipVoice 的参考，借助原句响度变化和时长校准表达。没有独立的情绪分类器或人物身份跟踪器。短促对白、耳语、方言、哭喊和多人抢话容易失真，同一人物前后也可能变声。
- 自动模式按约 8–11 秒分段，选取低能量处切开。SRT 模式尽量避开句中切割。首段延迟与电脑配置、语速和对白密度有关。处理跟不上时播放器会等待，长片可能在切点丢字或出现轻微底噪。暂不接管其他应用的音频，不支持直播、受保护视频或手机端。
- Spleeter 估算背景轨，会误分音乐、歌声和环境音。背景声设为 0 可只听生成的中文。保留度不等于原始混音还原度。
- 单文件上限 6 GB。临时磁盘用量约为两份原视频再加每分钟约 23 MB。优先测试短片。处理时保持页面在前台。一次只打开一个任务。
- 合成存在随机性，个别字可能含混或读错。SRT 译文可人工修正。时间对齐针对语句，不修改画面和人物口型。
- 仅使用你有权处理且有声音使用授权的素材。生成内容对外分享时应说明为 AI 配音。程序默认在本机回环地址提供界面，推理过程不调用云端 API，不收集用户素材。

## 常见问题

- 下载报错时保留窗口中的错误信息。网络恢复后重新启动，已通过 SHA-256 校验的模型会复用。若有另一台已成功安装的电脑，也可以在有权使用这些模型的前提下复制完整 models 目录。不要关闭校验。
- 若窗口提示 DLL load failed 或 VCRUNTIME 缺失，可检查 [Microsoft Visual C++ x64 运行库](https://aka.ms/vs/17/release/vc_redist.x64.exe)。若示例正常而自己的片源无声，先确认第一条音轨为英文、字幕为 UTF-8 且时间对应。
- 打开本地页面时如果端口变化，请使用这次启动窗口里的新网址。不要将服务暴露到公网。

## 开发与测试

Python 3.12，建议在独立虚拟环境运行。安装命令如下。

~~~shell
python -m pip install -r requirements.txt
python models.py
python app.py
~~~

运行快速测试用 `python -m unittest discover -s tests -v`。设置环境变量 `RUN_MODELS=1` 后会额外执行真实样片测试。GitHub Actions 提供 Windows 基础检查，手动触发工作流时才下载模型并处理视频。模型存放位置可用 OPENDUB_MODELS 指定，启动脚本的下载目录固定为 models。

| 组件 | 工作 |
| --- | --- |
| app.py · web/ | 随机端口的本机服务、分段试听、双语台词和导出 |
| engine.py | 音轨解码、对白分离、语音识别、翻译、生成与混音 |
| models.py | 获取固定校验值的模型文件，按白名单提取 |
| tests/ | 授权检查、字幕读写、断句、音频时长和端到端测试 |

## 来源与许可

仓库原创程序代码暂用 MIT。第三方代码、模型和数据由各自许可管理，源码包未附模型权重。发布模型或用于商业项目前请单独核对相应许可。

- [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) 提供本地推理和模型下载。[ZipVoice](https://github.com/k2-fsa/ZipVoice) 用于跨语言参考音色合成，[Vocos](https://github.com/gemelo-ai/vocos) 用于波形合成，[Spleeter](https://github.com/deezer/spleeter) 用于两轨分离。
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper) 和 [tiny.en](https://huggingface.co/Systran/faster-whisper-tiny.en) 用于识别，[CTranslate2](https://github.com/OpenNMT/CTranslate2) 用于本地推理。
- [Argos Translate](https://github.com/argosopentech/argos-translate) 英译中 1.9 模型。原模型 OPUS-MT，Jörg Tiedemann、Santhosh Thottingal，2020，CC BY 4.0。模型说明随资源下载。
- [FFmpeg](https://ffmpeg.org/) 由 imageio-ffmpeg 提供。示例由原创对白、Flite 合成人声（slt、rms）与程序合成伴奏组成，并非真人录音。
