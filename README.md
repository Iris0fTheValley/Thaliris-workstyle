# Thaliris Workstyle

[English](README.en.md) · [离线配置页](https://github.com/Iris0fTheValley/Thaliris-workstyle/releases/latest/download/profile.html) · [仅下载技能](https://github.com/Iris0fTheValley/Thaliris-workstyle/releases/latest/download/workstyle.zip) · [试用任务](docs/trials.md) · MIT

让代理在做决定时看到相关偏好。一个人、一台电脑、一个模型就能用。可以单独装在 Codex 或 Claude Code，Thaliris 是可选项。

比如你说「帮我把一批预览做完，今天还要在这台电脑上开会」。同一条需求，使用者不同，做法也应该不同。

| 使用者 | 代理此时应该知道什么 | 希望它怎样行动 |
| --- | --- | --- |
| 个人创作者 | 只有一台笔记本 | 本地批处理，会议期间暂停重活 |
| 小型工作室 | 有获准的渲染节点，软件版本偶尔不同 | 先核对兼容性，传一次素材，只取关键预览 |
| 两者都在改错字 | 现有指令已足够 | 直接改，不查渲染偏好 |

## 先试再装

从[发行页](https://github.com/Iris0fTheValley/Thaliris-workstyle/releases/latest)下载完整源码并解压。单独试配置可以下载 `profile.html` 在本机浏览器打开。页面可以预览不同决策会看到的内容，不会连接代理、写入配置或上传资料。导出操作会下载一个文件。

用 Python 3.10+ 从仓库根运行下面两行，不需要第三方库、模型密钥或机器集群。系统使用 `python3` 时替换命令名。

```sh
python -I skills/workstyle/scripts/workstyle.py --profile examples/solo.json show compute
python -I skills/workstyle/scripts/workstyle.py --profile examples/studio.json show compute
```

把第二行的 `compute` 换成 `creative`。你应该只看到创意相关提示。示例中的工具都是虚构的。还可以[用一次调用检查一批文档](examples/batch/README.md)，观察哪些中间信息可以留给脚本。

## 带到你的环境

1. **先选一件反复不顺的事。** 例如代理常把整批素材反复上传。描述你想保留的结果、有效的做法和例外。只写一条也可以。
2. **安装技能。** 把 [skills/workstyle](skills/workstyle/SKILL.md) 整个目录复制到下表中的一个位置。若已经存在，先对比。不要把私人配置放进技能目录。
3. **选择偏好。** 从离线页导出，或复制一个示例再编辑。保存到用户主目录下的 `.config/thaliris-workstyle/profile.json`，按需新建父目录。已有配置先备份。也可以用[命令行初始化](skills/workstyle/references/setup.md)。
4. **检查。** 在仓库根运行 `python -I skills/workstyle/scripts/workstyle.py check`。在新会话先显式调用一次，再用相似的普通需求测试自然触发。不同宿主的发现时机不同。

| 使用方式 | 放置位置或入口 |
| --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | `~/.agents/skills/workstyle/` 或项目的 `.agents/skills/workstyle/`，用 `$workstyle` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `~/.claude/skills/workstyle/` 或项目的 `.claude/skills/workstyle/`，用 `/workstyle` |
| 其他终端代理 | 让它从受信任的安装目录调用 `python -I scripts/workstyle.py show 主题` |
| 只有聊天窗口 | 在离线页预览某一主题，只把愿意分享的几句话交给模型 |
| Thaliris | 见[如何分配给角色](docs/thaliris.md) |

试着把下面这段交给你的代理。

> 用 workstyle 帮我改进一项反复出现的工作。先问我上次最难受的一步和一次例外，再给出一条可修改的偏好，告诉我它会影响哪个决定。先别改文件，也别扫描聊天记录。

**边界。** 这是按主题查询的技能。宿主和模型决定是否调用。它不会自动读历史、调度机器、切换模型、修改权限或保证降低成本。配置只提供建议。被查出的文字可能进入模型上下文，不要写入秘密。卸载时移除安装的技能目录即可，私人配置由你保留或另行删除。

## 怎样知道它值得留下

想让代理主动发现反复纠正或明显返工，可以单独启用[自动复盘脚本](automation/README.md)。默认仅本地筛选，可选跨项目对照、真实任务试用与自动回滚。

用[同题对照](docs/trials.md)检查该用时有没有用、不该用时有没有打扰、最后结果有没有变好。有用的贡献包括失败样本、不同宿主的触发差异和可复用的本地脚本。只提交合成或已获授权且脱敏的材料。

想调整已有规则时，可以请 `workstyle` [复盘一条偏好](docs/trials.md#复盘一条偏好--review-a-preference)，用你授权的本地案例提出小改动，再用新例和反例检验。

[设计取舍与参考](docs/design.md) · [主项目](https://github.com/Iris0fTheValley/Thaliris) · [许可证](LICENSE)
