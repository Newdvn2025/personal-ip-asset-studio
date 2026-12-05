# 用真实资产导出 HTML 总览

这个总览用于浏览已交付的图片以及明确标记的样稿。把项目清单写成 JSON，图片嵌入一个可离线打开的 HTML 文件。原生全景海报由图像生成工具另外生成，也可以作为实际图片嵌入这份总览。期望中但尚未生产的内容可用「待补」或「已跳过」显示。

## 准备项目清单

在项目根目录保存 UTF-8 的 `overview-manifest.json`。下例不依赖图片，可直接运行。准备好图片后，在相应条目添加 `image` 并改成 `ready` 或 `preview`。

```json
{
  "title": "个人 IP 数字资产总览",
  "name": "我的工作室",
  "positioning": "陪刚起步的创作者把内容做成一套可执行流程",
  "bio": "分享从选题到交付的实作经验。",
  "personal_dna": "记录已验证的本人发型、脸型和镜框特征。",
  "style_dna": "简洁留白、自然光、清楚的信息层级。",
  "colors": [
    {"name": "主色", "hex": "#342669"},
    {"name": "强调色", "hex": "#D6EB78"}
  ],
  "sections": [
    {
      "title": "平台应用",
      "description": "首发平台的图片与进度。",
      "cards": [
        {
          "title": "主页背景",
          "status": "pending",
          "caption": "待头像确认后制作。"
        }
      ]
    }
  ]
}
```

与清单同目录下已有 `01-形象与头像/头像.png` 时，可添加以下顶层字段。第一个颜色用作主页定位区域的背景色，第二个用作细节强调。

```json
{
  "avatar": {
    "title": "主页头像",
    "image": "01-形象与头像/头像.png",
    "alt": "圆形裁切下仍可看清本人辨识特征的头像",
    "status": "ready"
  }
}
```

| 字段 | 内容 |
| --- | --- |
| `title`、`positioning` | 必填非空字符串。分别是总览标题和账号主张 |
| `name`、`bio`、`personal_dna`、`style_dna` | 可选非空字符串。可省略，换行会保留在简介与 DNA 文本中 |
| `colors` | 可选数组。每项是 `{"name":"主色","hex":"#342669"}`，颜色使用六位十六进制 |
| `avatar`、`native_panorama` | 可选资产卡片。分别显示在定位区和原生海报区 |
| `sections` | 可选数组。分区填 `title`、可选 `description` 和至少含一个资产卡片的 `cards` |
| 资产卡片 | `title` 必填，可填写 `image`、`alt`、`caption` 和 `status`。有图时默认 `ready`，`preview` 表示样稿。 `pending` 或 `skipped` 需要说明文字，省略图片 |

图片仅使用用户批准进入总览的本地 PNG、JPEG 或 WebP。路径从清单目录起算，只用正斜杠。使用有含义的替代文字，尤其是流程图和数据图。导出器嵌入图片原始字节，因此图片本身须是可分享的交付文件，包括其元数据。原始照片、私有参考和只作生成输入的素材留在制作项目内。

## 导出与验收

用 Python 3.9 或更新版本运行，路径含空格时加引号。

```bash
python3 /path/to/personal-ip-asset-studio/scripts/render_overview.py \
  "/path/to/project/overview-manifest.json" \
  "/path/to/project/05-平台交付/数字资产总览.html"
```

在本机浏览器分别以窄屏和宽屏查看。确认头像、标题、段落和配色可读，长海报能完整显示，平台资产与说明能逐项对应。把 HTML 单独移到其他目录再打开，确认图片仍可显示。图片和样式已内嵌，可以直接交付这个 HTML。
