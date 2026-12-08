# 软件声明源

index.json 列出软件 ID、相对路径与 SHA-256。通过静态 HTTPS 或本地 file URI 分发。

旧目录中仅声明配置的项目没有可迁移的安装规则：agent-skills, btop, clion, desktop-fonts, ghostty, npm, pycharm, rider, vscode。

## 在本机启用

安装 dotfile-viewer 0.3 后，从本仓库根目录运行：

```sh
index_uri="$(python3 -c 'from pathlib import Path; print(Path("index.json").resolve().as_uri())')"
dotfile-viewer source update --uri "$index_uri"
dotfile-viewer scan --json
```

目标 Mac 也需要刷新自己的声明源。通过 HTTPS 分发时，保留索引和 `software/items/` 的相对位置。

## 修改声明

每个软件 ID 对应一份 `software/items/<id>.toml`。修改后用 `shasum -a 256 software/items/<id>.toml` 计算文件摘要，更新 `index.json` 对应条目。新增或移除 ID 时一起核对安装依赖。使用临时缓存执行 `source update`，可在发布前验证全部文件摘要及平台依赖图。
