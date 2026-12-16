# manu/tools/ · 工具脚本

> **定位**：本目录放**工程自用的小工具**（纯标准库，本机零安装可跑）。
> 「怎么做」的方法论在 `manu/skills/`；这里只放可执行脚本。

| 脚本 | 作用 | 退出码 |
|:--|:--|:--|
| `check_memory.py` | memory / skill / 零数据自检闸门：必需文件、导航表引用、四层版本日期、memory 无代码围栏、skill frontmatter、疑似密钥扫描、git 零数据 | 0 全绿 / 1 有问题 |

## 约定

- **纯标准库**，不引入第三方依赖（本机零安装可跑）。
- 只读检查为主；任何写操作必须显式说明并落在工程内。
- 与 `manu/skills/install_project_skills.sh` 分工：后者负责 skill 部署 ＋ md5 校验；本目录负责 memory / 仓库卫生。
