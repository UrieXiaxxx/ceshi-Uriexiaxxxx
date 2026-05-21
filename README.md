# 商品多角度图片生成器

一个基于AI的商品图片多角度生成工具，帮助电商卖家快速生成商品的多视角展示图片。

## 功能特点

- 📷 上传单张商品图片
- 🔄 自动生成多角度视图（正面、背面、左右侧、顶部、斜视角）
- ✂️ 自动抠图处理
- 📥 批量下载生成结果
- 🆓 支持多种免费AI API

## 文件说明

| 文件 | 说明 |
|------|------|
| `integrated-multi-angle-generator.html` | **推荐使用** - 一键集成版本，支持多个API |
| `china-multi-angle-generator.html` | 国内可用平台指引版本 |
| `hf-multi-angle-generator.html` | HuggingFace集成版本 |
| `product-angle-generator.html` | 基础版本 |

## 使用方法

1. 打开 `integrated-multi-angle-generator.html`
2. 点击"API配置"，选择API服务商并输入密钥
3. 上传商品图片
4. 点击"一键生成"
5. 下载生成结果

## 支持的API平台

- **ModelScope**（阿里魔搭）- 推荐国内用户
- **SiliconFlow**（硅基流动）- 新用户免费额度多
- **liblibAI**（哩布哩布）- 国内最大SD平台
- **百度文心一格**
- **模拟模式** - 无需API，CSS变换效果

## 获取免费API Key

- [ModelScope](https://modelscope.cn/my/myaccesstoken)
- [SiliconFlow](https://cloud.siliconflow.cn/)
- [liblibAI](https://www.liblibAI.com/)

## 技术栈

- HTML5 + CSS3
- Tailwind CSS
- JavaScript (原生)
- Canvas API（图像处理）

## 许可证

MIT License