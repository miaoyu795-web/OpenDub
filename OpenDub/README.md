# OpenDub · 中文配音台

**0.2 本地增强版**　打开本地英文 MP4，分段生成普通话配音。第一段就绪后可开始观看，后续片段在后台生成。可以切回英文、逐句试听和导出。

![本地配音台](examples/interface.jpg)

## 中文人声音量

在「声音设置」里上下拖动中文人声旋钮，或使用滚轮和方向键。双击恢复 1×，Home 和 End 分别设为 0× 和 2×。1× 按每句原对白的均方根电平匹配，0× 只保留背景，2× 将配音振幅加倍。混音会对较大的峰值柔和限幅。中文试听时即时生效，下载 MP4 或 WAV 时按当前设置重新混音。分轨缓存和混音 WAV 合计约占每分钟 42 MB，另需原视频和成片空间。

## 离线语境翻译与音色

首次安装基础版后，关闭运行窗口，再双击 Enhance.cmd。额外下载约 2.56 GB，需要可运行 llama.cpp Windows x64 Vulkan 版的环境。之后使用外层的启动离线配音.cmd。已安装增强模型时默认选择声纹匹配和语境翻译。可以改选逐句参考和快速翻译。

- 解说或独白用「单人 · 锁定音色」。多人对话使用声纹匹配，每次任务独立建档。开头两段尽量选清楚且足够长的参考，此后沿用，每句保留自己的时长和响度起伏。音色偏离时最多额外合成一次并比对。
- 试听双语台词区的角色编号。若分错人，导出双语 SRT，在英文行首把同一人的编号改成相同标记，例如 [A] 或 [2]，再导入。标记支持英文字母、数字、下划线和短横线，最多 24 个字符。保留中文可锁定译文，删掉相应中文行可重译。
- 语境翻译读取最近 10 句，并从最近 48 句中找回久未出声角色的上一句。另参考本组最多 8 句及预读片段内最多 6 句后文，参考角色和可选的场景说明。不会查看视频画面，也不会联网查梗。英文识别有误、讽刺主要靠表情或流行语太新时仍可能误译。可导入准确英文 SRT 和补充背景。缺失或无效译文会改用快速翻译并在台词区标明。
- 推理使用 [Qwen3-4B-Instruct-2507 GGUF](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF)、[llama.cpp](https://github.com/ggml-org/llama.cpp/releases/tag/b13504) 和 [3D-Speaker 英文声纹模型](https://github.com/k2-fsa/sherpa-onnx/releases/tag/speaker-recongition-models)。遵守各模型与运行库许可。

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

- 声纹按对白片段匹配，无法拆开同一时间的多人抢话。短句、耳语和背景人声可能分错人。固定参考音色仍有合成波动。预读下一段会增加首段等待时间。
- 自动模式按约 8–11 秒分段，选取低能量处切开。SRT 模式尽量避开句中切割。首段延迟与电脑配置、语速和对白密度有关。处理跟不上时播放器会等待，长片可能在切点丢字或出现轻微底噪。暂不接管其他应用的音频，不支持直播、受保护视频或手机端。
- Spleeter 估算背景轨，会误分音乐、歌声和环境音。背景声设为 0 可只听生成的中文。保留度不等于原始混音还原度。
- 单文件上限 6 GB。临时磁盘用量约为两份原视频再加每分钟约 42 MB。优先测试短片。处理时保持页面在前台。一次只打开一个任务。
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
