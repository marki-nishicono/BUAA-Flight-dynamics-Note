# BUAA 飞行力学笔记参考（V0.99）

> 飞机性能指标考察与操纵性设计 · 北京航空航天大学航空科学与工程学院课程参考笔记

[![Release](https://img.shields.io/badge/Version-0.99-20B2AA.svg)](https://github.com/marki-nishicono/BUAA-Flight-dynamics-Note/releases)
[![LaTeX](https://img.shields.io/badge/Engine-XeLaTeX%20%2B%20ElegantBook-1B365D.svg)](#本地编译指南)

---

## 📖 简介

本仓库收录《飞行力学笔记参考》**V0.99** 的完整模块化 LaTeX 源码、全部章节插图素材及科学示意图生成脚本。**最新编译完成的成品 PDF（`飞行力学 V0.99.pdf`，73 页）请前往右侧 [Releases](https://github.com/marki-nishicono/BUAA-Flight-dynamics-Note/releases) 页面直接下载。**

本笔记脱胎于 2023 年北航《飞行力学》课程课件、习题与课堂答疑记录（初始版本 V0.9 由 Marki 与 Buaaerzjy 共同发起编写），并于 2026 年末在 AI（Gemini 与 Codex）协同辅助下补齐了“降落性能”、第 6 章“动稳定性与动操纵性”、第 7 章“操纵稳定性（选修·非必修拓展）”，完成了全书 931 处公式对照原版课件的逐条核验与第 5 章机理示意图重绘。

## 📚 章节目录

- **前言与全书符号统一性规定**（含 V0.99 前言与 V0.9 前言）
- **第 1 章** 飞机的质心运动方程
- **第 2 章** 刚性飞行器的动力学方程
- **第 3 章** 飞机的飞行性能（含完整 **3.3.3 降落性能**）
- **第 4 章** 飞机纵向静操纵性
- **第 5 章** 横航向稳定性（全章 7 张机理示意图已 300 DPI 重绘并规范排布）
- **第 6 章** 飞机的动稳定性与动操纵性（含纵/横航向模态推导、阶跃响应仿真、偏航阻尼器/增稳回路与航空史案例）
- **第 7 章** 飞机的操纵稳定性（选修·非必修拓展：铰链力矩、松杆中性点、杆力梯度、每 $g$ 杆力与重心包线、Bode 频响、电传飞控与 PIO）

## 🗂️ 仓库结构

```text
.
├── 飞行力学.tex                  # 主文档入口
├── preamble.tex                 # 导言区宏包与版面配置
├── elegantbook.cls              # ElegantBook v4.5 模板类文件
├── reference.bib                # 参考文献
├── chapters/                    # 按章节拆分的 .tex 源码
│   ├── frontmatter.tex
│   ├── symbols.tex
│   ├── ch01_centroid.tex
│   ├── ch02_rigid_body.tex
│   ├── ch03_flight_performance.tex
│   ├── ch04_longitudinal_static.tex
│   ├── ch05_lateral_static.tex
│   ├── ch06_dynamic_stability.tex
│   └── ch07_control_stability.tex
├── figures/                     # 按章节规范管理的全部插图素材与映射清单
│   ├── common/
│   ├── ch01/ ... ch07/
│   ├── archive_ch05_originals/  # 第 5 章重绘前的原图备份
│   └── README_manifest.md
└── scripts/                     # 示意图绘制与项目完整性校验脚本
    ├── generate_diagrams.py
    ├── redraw_ch05_schematics.py
    ├── extract_slide_figures.py
    └── verify_full_project.py
```

## 🛠️ 本地编译指南

本项目使用 **XeLaTeX + Biber** 编译（需安装 TeX Live 含 `xeCJK`、Fandol/思源中文字体及 `biber`）：

```bash
xelatex 飞行力学.tex
biber 飞行力学
xelatex 飞行力学.tex
xelatex 飞行力学.tex
```

如需重新生成自定义 Matplotlib 示意图（需安装 `numpy`、`matplotlib`、`Pillow` 及 `Noto Sans CJK SC` 字体）：

```bash
python3 scripts/generate_diagrams.py
python3 scripts/redraw_ch05_schematics.py
```

## 🙏 致谢与许可

- 感谢飞行力学课程的老师与助教们在编写过程中的耐心答疑，感谢张俊扬（Buaaerzjy）同学在 V0.9 阶段的共同编撰，感谢三年来不断催更与反馈纠错的同学们，感谢 Caleb 的支持。
- 感谢知乎军事航空摄影博主 **@雪乃视界（猫头鹰视界）** 授权本手册引用歼-11BS、空警-500A、歼-20 等高清实拍作品（正文配图均保留原摄影师署名与水印）。
- 本项目排版基于 [ElegantBook](https://github.com/ElegantLaTeX/ElegantBook)（LPPL 1.3c 协议，详见 [License](License)），特此致谢 ElegantLaTeX 开发团队。

> 本手册版本号定格在 **0.99**，永远在改正的路上。欢迎通过 Issue / PR 继续纠察指正！
