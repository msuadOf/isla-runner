首次scheduler请求启动0.369秒返回127：本地command_task需预建inputs链接，缺launch.sh，未启动isarch或scope。失败证据完整保留startup-failure/。现按既有prepare-run.py做法建立声明输入的只读链接；任务argv/模型/配置/二进制不变，仅重提交启动请求，实际judge仍只运行一次。
