# ComfyUI · vgenv Video

Four community nodes for the [independent vgenv video API](https://vgenv.com/en/minimax-h3-api). This is an early preview. The node logic has unit tests. Live paid generation in ComfyUI has not been verified.

1. Clone this repository into `ComfyUI/custom_nodes/comfyui_vgenv`. Use a recent ComfyUI with VIDEO support. Set `VGENV_API_KEY` in the server environment and restart.
2. Import `quote-workflow.json` and connect the string output to a text viewer. Quotes send prompts and any selected images to the remote service. Images leave your machine.
3. For a paid job, use a trusted single-user host. Enable `VGENV_ALLOW_PAID=1` on that host, restart and select Text, Image (one first frame) or Reference (1–9 images). Set a unique 8–80 character submission key and confirm the charge with `confirm_paid`. Connect VIDEO to Save Video. Only reuse a key for the identical request. Quotes do not lock prices. Stopping local polling does not cancel a remote job.

Never enable paid mode on a shared server or run untrusted workflows. Clear submission keys and approvals before sharing. To test without API calls, install Pillow and NumPy and run `python -m unittest test_nodes`.

## 中文说明

将整个目录放入 ComfyUI/custom_nodes，使用支持 VIDEO 的近期 ComfyUI。依赖宿主的 Pillow。仅在可信、单用户环境设置 VGENV_API_KEY 后重启。服务器会向 [vgenv](https://vgenv.com/en/minimax-h3-api) 发送提示词和所选图像，报价同样涉及上传。禁止将密钥写进工作流。

先执行 Estimate Cost 并接入文本预览。当前固定 Base、768p、16:9。确认价格后，在服务端设置 VGENV_ALLOW_PAID=1 并重启。选择 Text、Image（单张首帧）或 Reference（1–9 张批次），使用新的 8–80 位字母数字、短横线或下划线组成的 submission_key，打开 confirm_paid，将 VIDEO 接入 Save Video。重复相同请求沿用原键，换参数或新任务要换键。报价不锁价；中断轮询不会取消远程收费任务。不要运行来路不明的工作流。导出前清空键并关闭确认。

测试安装 numpy 和 Pillow 后在本目录执行 python -m unittest test_nodes。发布前核验 Registry PublisherId、仓库和原生宿主输出。

quote-workflow.json 是可导入的仅报价模板。首次运行前连接文本预览节点以查看金额。付费节点返回原生 VIDEO 与任务 ID。宿主需安装近期 ComfyUI，独立测试不代表已经通过 Registry 审核。
