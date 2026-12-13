# arcloom-router

用 `Router([primary, alternate], long_at=300)` 装到 Profile.model。请求达到指定字符数时优先第二个模型。运行时仅对传输错误、超时、429 和选定的 5xx 按序切换，每个候选至多一次。每次重新准备上下文、扣除模型步数并记录真实模型名。鉴权失败、无效动作和残缺帧停止。切换会将同一份允许的资料发送给后备端点，配置前确认数据范围。直接调用 decide 只用首选模型。

安装内核、Chat Completions 适配器和本包。`python -m unittest discover -s tests -v` 为离线验收。安装配置、上下文和物流包后可用 `python -m arcloom_config examples/route.json "Where is ORD-1001?"`，示例要求本机两个兼容端点或将地址改成自己的。key_env 指向凭据变量名。真实模型实验 `python examples/live.py` 从 DEEPSEEK_API_KEY 取密钥，调用受计费的远端模型，只使用合成订单。
