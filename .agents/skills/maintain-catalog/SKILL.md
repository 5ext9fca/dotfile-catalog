---
name: maintain-catalog
description: 在 dotfile-catalog 中新增、修改或审查软件安装声明。适用于调整 catalog/*.toml 的平台覆盖、安装方式、检测路径与依赖，以及排查目录校验失败。
---

# 维护软件声明

从仓库根目录操作。先定位 `catalog/<id>.toml`，再找使用相同安装方式和目标的条目作参考。目录收录用户主动安装的软件和独立工具，原生包的传递依赖交给包管理器解析。

## 编写目标规则

- 每个软件占用 `catalog/` 直属目录下的一个 TOML 文件。ID 匹配 `[a-z0-9][a-z0-9-]*`，其中 `all` 和 `none` 为保留字。修改既有 ID 前先查找引用。
- 顶层只写一个或多个 `[[rules]]`。每条用 `targets` 选择 `linux.apt`、`linux.dnf`、`linux.pacman`、`macos` 或 `windows`。安装方式、包名和其他字段完全相同时可合并目标。只改共享规则中的一个目标时，先拆出该目标，确保每个目标在整个文件中只出现一次。
- 有安装方式的规则需要非负整数 `order`。新增同一目标的备选方式时，在现有规则下增加 `[rules.methods.<方式>]` 子表。将 `preferred_method` 写在规则层，放在方式子表之前。单一方式可以省略首选，多种方式必须指定首选。`manual` 只能作为检测备选，只接受 `detect_files` 或 `detect_dirs`，保留路径的位置前缀，如 `path:git.exe`。
- 仅通过其他条目满足的目标只写 `targets` 和 `requires`。可对照 [Git 声明](../../../catalog/git.toml) 的 macOS 规则，以及同一文件中 Windows 的 winget 和 manual 两种方式。

## 选择依赖字段

- **整个目标都需要某软件**时，用规则级 `requires`，值为目录 ID 数组。
- **只有特定安装方式需要某工具**时，用该方式的 `install_requires`，值同样为目录 ID 数组。先核对 [README 中的隐含工具映射](../../../README.md#读取消费协议-v3)，已由方式引入的工具无需重复填写。
- **执行安装步骤前需要系统包**时，用该方式的 `system_packages`，填写目标包管理器识别的包名。此字段仅适用于全部目标均为 Linux 的规则，方式限于 `cargo`、`apt-repository`、`docker-ce`、`script`、`font-download`。例如 [Docker 的 APT 规则](../../../catalog/docker.toml) 将目录工具 `curl` 放入 `install_requires`，将配置下载源用的系统包 `ca-certificates` 放入 `system_packages`。

## 填写方式和环境

核对目标平台的实际包名、来源和检测路径。数组字段如 `packages`、`components`、`font_files`、`detect_files`、`detect_dirs` 和依赖列表均要求非空，元素为不重复的非空字符串。来源字段 `source_kind`、`source_url`、`source_repo`、`mirror_url` 以及密钥字段 `key_url`、`keyring` 均为字符串。脚本的 `shell`、`args`、`env` 和专用字段 `font_family`、`workload`、`fallback` 也用字符串。方式名和可用字段见[校验器](../../../tools/catalog.py)。

默认环境包含 `native` 和 `wsl`。若安装方式只适用于原生环境，在规则层写 `environments = ["native"]`。若 WSL 通过外部软件获得该能力，参照 Docker 的 Linux 规则填写 `provides` 和 `wsl_provider`。校验器会把外部提供方计入该条目在 WSL 中的可用性。

## 验证变更

在仓库根目录运行 `python3 tools/catalog.py check`。字段或目标错误按报错的文件、目标和方式定位。遇到依赖不可用、成环或环境不兼容时，沿报错链检查同一目标上的每个条目，包括备选方式的依赖和隐含安装工具。规则级 `requires` 须覆盖条目可用的全部环境，包括外部提供方支持的 WSL。`install_requires` 与隐含安装工具须覆盖该规则执行安装的环境，由 `environments` 指定。

运行 `python3 tools/catalog.py build`，在 `dist/catalog.json` 中核对 `software[id][target]` 的首选方式、依赖字段和目标范围。共享目标有拆分时一并对照其他受影响目标。提交声明源文件即可。
