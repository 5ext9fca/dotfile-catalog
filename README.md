# 软件声明目录

这个目录记录用户会主动安装的软件和独立工具。每个软件用一个 TOML 文件描述它在各平台的安装方式、依赖和检测路径。构建器把这些声明展开成一份 JSON，供安装工具读取。

## 维护声明

在 `catalog/<id>.toml` 中编辑软件声明，文件名就是消费者引用的软件 ID。下面是 [fd 的完整声明](catalog/fd.toml)，表示在 macOS 上通过 Homebrew 安装 `fd` 包。

```toml
[[rules]]
targets = ["macos"]
order = 20

[rules.methods.brew]
packages = ["fd"]
source_kind = "default"
```

给同一软件增加平台时，在原文件中补充规则。例如 Git 在 Windows 上首选 winget，同时支持检测手动安装的副本；在 macOS 上只需声明对 Xcode 命令行工具的依赖。具体写法见 [Git 声明](catalog/git.toml)。新增条目、选择依赖字段和排查校验错误时，参见[声明维护技能](.agents/skills/maintain-catalog/SKILL.md)。

在仓库根目录使用 Python 3.11 或更高版本运行：

```sh
python3 tools/catalog.py check
python3 tools/catalog.py build
```

`check` 校验所有声明和各目标的依赖关系。`build` 同样执行校验，成功后才替换 `dist/catalog.json`。生成文件无需提交。

## 读取消费协议 v3

消费者可以读取本地的 `dist/catalog.json`，也可以从静态 HTTPS 服务获取同一文件。先检查顶层的 `schema_version` 是否为 `3`，再按软件 ID 和目标读取 `software[id][target]`。dotfile-viewer 0.3 仅支持旧索引，读取此文件需要支持 v3 的消费者。

上面的 fd 声明会展开为以下结构（仅列出 fd）：

```json
{
  "schema_version": 3,
  "software": {
    "fd": {
      "macos": {
        "order": 20,
        "methods": {
          "brew": {"packages": ["fd"], "source_kind": "default"}
        }
      }
    }
  }
}
```

1. **定位目标和环境。** 目标键为 `linux.apt`、`linux.dnf`、`linux.pacman`、`macos` 或 `windows`。目标键缺失表示该软件没有声明该目标。省略 `environments` 时同时适用于 `native` 和 `wsl`。`provides` 标明软件提供的能力，`wsl_provider` 标明 WSL 下提供该能力的外部提供方。以 Docker 为例，WSL 可通过 Docker Desktop 满足对 Docker 的依赖，只有执行原生 Docker CE 安装时才需要准备该方式的前置工具。
2. **选择安装方式。** 只有一种方式时直接选用；有多种时按 `preferred_method` 选择默认方式。`manual` 仅用于检测。纯依赖规则只有 `requires`，例如 Git 的 macOS 规则展开为 `{"requires":["xcode-command-line-tools"]}`。
3. **准备依赖再安装。** `requires` 适用于整个目标，`install_requires` 仅适用于所选方式，两者均引用目录 ID。所选方式还隐含安装工具：brew 和 cask 使用 `homebrew`，pipx 使用 `pipx`，cargo 使用 `rust-toolchain`，rustup 使用 `rustup`。若该方式声明了 `system_packages`，先通过目标系统包管理器安装这些包。依赖优先于 `order`，可排序的条目按权重从小到大排列。
