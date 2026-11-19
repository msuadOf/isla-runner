# 完整STORE缓存的Bin读取声明

来源任务 `fullsym4-store-opt`。仅manifest的formats声明保留Bin条目；保留全部路径、分段、来源、名称、前态及完整性。原双格式缓存不改，没有剪裁路径或补造样本；原生加载器仍执行完整DTO往返检查。这里只为避免传输已不使用的JSON格式。
