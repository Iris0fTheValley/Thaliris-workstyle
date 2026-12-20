# 为什么这样拆 · Design

偏好决定取舍，技能提示何时查，工具负责执行，宿主管权限。使用者换机器时只改自己的配置。基础版本没有常驻进程，不读取历史，也不要求安装调度框架。即使没有工具，仍然能讨论如何选。

A preference guides a decision. A skill helps find it. Tools perform work under host permissions. Start with one decision where two people would reasonably choose differently.

- [Agent Skills](https://agentskills.io/specification) gives the directory a portable shape. Host discovery and permissions still differ. [OpenAI's skill evaluation guide](https://developers.openai.com/blog/eval-skills) motivates testing both activation and behavior.
- [SkillsBench](https://arxiv.org/abs/2602.12670) found uneven effects across tasks. [Research on repository instructions](https://arxiv.org/abs/2602.11988) documents context costs. Neither evaluates this project. Keep a negative control in [local trials](trials.md).
- [Programmatic tool calling](https://www.anthropic.com/research/advanced-tool-use) illustrates how intermediate results can stay out of model context. The [batch example](../examples/batch/README.md) demonstrates the principle with ordinary Python.
- For cross-host distribution, evaluate [agentsync](https://github.com/x0c/agentsync). For parallel coding sessions, see [Agent Orchestrator](https://github.com/OrchestratorInc/agent-orchestrator). Neither is required here. For long-running tasks with managed delegation see [Thaliris](thaliris.md).

只在当前用户同意时保存个人偏好。适用环境变了就重新比较。欢迎贡献一组可复现的选择、失败和例外，避免把个人设备、账号或授权写成公共默认值。
