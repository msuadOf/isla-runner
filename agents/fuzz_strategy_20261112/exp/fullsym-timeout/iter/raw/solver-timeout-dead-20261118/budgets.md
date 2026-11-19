PMP64 LOAD/STORE，-T 32，单次 SMT 5 秒，逐路径 120 秒，程序 120 秒，scheduler 外限 150 秒，4090 32 GiB。
PMP=2 两输入，T32，逐路径 30 秒，程序 900 秒，scheduler 外限 1000 秒，本机 96 GiB，使用缺省 SMT 时限。
附加 LOAD 收尾探针，T32，单次 SMT 1 秒，逐路径 10 秒，程序 120 秒，scheduler 外限 150 秒，4090 32 GiB。缩短逐路径时限以观察自然收尾的 66。
