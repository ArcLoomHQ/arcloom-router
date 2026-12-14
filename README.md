# arcloom-router

根据请求选择候选模型，让临时故障切换遵守宿主的计数和请求预算。

**Python 3.9+** · [版本 0.1.3](pyproject.toml) · [源码](src/) · [ArcLoom 内核](https://github.com/ArcLoomHQ/arcloom) · [Apache-2.0](LICENSE)

## 安装

在 [ArcLoomHQ](https://github.com/ArcLoomHQ) 下检出以下依赖仓库，与本仓库放在同一级目录。安装命令包含下方示例和测试所需的本地组件。

[arcloom](https://github.com/ArcLoomHQ/arcloom)、[arcloom-chat-completions](https://github.com/ArcLoomHQ/arcloom-chat-completions)

激活虚拟环境，在本仓库根目录执行。

```shell
python -m pip install ../arcloom ../arcloom-chat-completions .
```

## 快速开始

离线检查长度阈值，不请求外部端点。将以下代码保存到临时目录下的 `demo.py`，用当前环境执行 `python demo.py`。

```python
from arcloom.contracts import Task
from arcloom_router import Router, chat_model

models = [chat_model("https://example.invalid", name) for name in ("small", "large")]
router = Router(models, long_at=4)
print(router.candidates(Task("q", "long"))[0].name)
```

预期输出

```text
large
```

## 使用说明

### 限制候选

`allowed(task, model)` 可按数据范围拒绝不适合的备用端点，required 指定能力。rank 可按价格或质量计算排序键。failure_limit 和 cooldown 控制临时错误的跳过期，backoff 启用带随机抖动的等待。鉴权失败直接停止。路由列表内没有合格模型时返回 no_eligible_model。

用 `Router([primary, alternate], long_at=300)` 装到 Profile.model。请求达到指定字符数时优先第二个模型。运行时仅对传输错误、超时、429 和选定的 5xx 按序切换，每个候选至多一次。每次重新准备上下文、扣除模型步数并记录真实模型名。鉴权失败、无效动作和残缺帧停止。切换会将同一份允许的资料发送给后备端点，配置前确认数据范围。直接调用 decide 只用首选模型。

安装内核、Chat Completions 适配器和本包。`python -m unittest discover -s tests -v` 为离线验收。安装配置、上下文和物流包后可用 `python -m arcloom_config examples/route.json "Where is ORD-1001?"`，示例要求本机两个兼容端点或将地址改成自己的。key_env 指向凭据变量名。真实模型实验 `python examples/live.py` 从 DEEPSEEK_API_KEY 取密钥，调用受计费的远端模型，只使用合成订单。

通过 `route(models, required=["native_tools", "stream"])` 建立配置时，至少一个候选必须同时满足两项要求。检查发生在读取凭据和创建客户端前。支持声明 `chat`、`stream`、`native_tools`、`image_input` 和 `json`。静态声明只说明适配器开启了对应选项，远端是否接受仍须实际调用。直接构造 `Router` 时保留运行期筛选。

## 测试与验证

在仓库根目录运行[测试用例](tests/)。

```shell
python -m unittest discover -s tests -v
```

上面的快速示例和回归测试不需要远程模型凭据。提交问题时请附上 Python 版本、最小输入和预期结果，并删去本地凭据与用户数据。

## 许可证

本项目采用 [Apache License 2.0](LICENSE)，SPDX 标识为 `Apache-2.0`。
