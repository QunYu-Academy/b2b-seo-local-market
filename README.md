# 外贸 B2B 小语种市场与建站规划 Skill

群鱼学院 · `v1.0.0` · `$b2b-seo-local-market`

先做完英文站，再为目标市场单独建站。以德国站为例，英文站能说明你能供哪些机型，德国买家怎么搜、哪些需求值得单独建页，要从德国原表和当地同行页面中找答案。

**已经上过英文站课程的学员，只需要多记一个入口。** 用这个 Skill 接手英文站交接、独立项目和资料核对。建站规划和页面优化继续使用原来的[网站架构 0.11.0](https://github.com/QunYu-Academy/b2b-seo-site-architecture/tree/v0.11.0)和 [On-page 2.14.0](https://github.com/QunYu-Academy/b2b-seo-onpage/tree/v2.14.0)。

## 安装到 Codex

复制下面这段话发给 Codex。已有整套课堂安装包且版本一致时，跳过这一步。

```text
请用 $skill-installer 安装群鱼学院的小语种市场与建站规划 Skill。
https://github.com/QunYu-Academy/b2b-seo-local-market/tree/v1.0.0/skills/b2b-seo-local-market
请核对版本是 1.0.0。已有同名 Skill 时先对比版本，保留本机定制。此次只安装。
```

也可下载[独立安装 ZIP](https://github.com/QunYu-Academy/b2b-seo-local-market/releases/download/v1.0.0/b2b-seo-local-market-1.0.0.zip)和 [SHA-256 校验文件](https://github.com/QunYu-Academy/b2b-seo-local-market/releases/download/v1.0.0/b2b-seo-local-market-1.0.0.zip.sha256)。解压后把整个 `b2b-seo-local-market` 文件夹放进 `~/.codex/skills/`，自定义了 `CODEX_HOME` 时放到它的 `skills/` 下。重新打开项目后调用。检查脚本使用 Python 3.11 或更新版本，读取 XLSX 需要 openpyxl，也可保留原表并另存成 CSV。

## 第一步　在英文站项目完成交接

先检查英文站的分类、型号和询盘路径。能打开的预览站就可以交接，无需等待排名。

```text
用 $b2b-seo-local-market 帮我检查英文站，准备做德国德语站。
请核对产品、代表页和询盘路径，生成英文站交接清单.md，列出允许复用的材料和清单完整路径。
缺什么就告诉我该回到哪一步。保留英文站原表和页面。
```

## 第二步　单独打开目标站项目

在电脑上新建与「挖掘机英文站」并列的「挖掘机德国站」文件夹。用 Codex 把德国站文件夹作为**独立项目**打开。只在原项目里新开聊天，工作目录仍是英文站。请将下文中的示例市场、产品和路径换成自己的资料。

```text
用 $b2b-seo-local-market 核对当前项目是德国站。英文交接清单在【粘贴上一步给出的完整路径】。
我们向德国设备经销商销售小型挖掘机，目标是收到带型号和数量的询价，页面使用德语。
请在当前项目的「网站架构资料」下建好四个资料夹，把用途和实际路径写进 AGENTS.md。
列出四条路径，先带我查本地种子词和同行，再告诉我该从德国库导出哪些表。
```

## 第三步　在德国站项目放入四类德国资料

| 位置 | 要放什么 |
| --- | --- |
| 01 产品种子词拓词表 | 逐个本地种子的拓词原件，保留原词、国家库和可取得的搜索指标 |
| 02 同行网站名单 | 当地可比厂商和经销商的域名、实际页面、角色和选择理由 |
| 03 竞品排名关键词 | 按名单逐家导出关键词、自然排名、完整落地网址。课堂可先看前 30 位 |
| 04 竞品 Top Pages | 按同一名单、国家库和网址范围导出页面网址、整页排名词数和估算自然流量。课堂可先看排名词数大于 1 的页面 |

保存原始文件，记录导出日期和筛选范围。公司介绍与产品目录放在「网站架构资料」总目录。英文原表留在英文项目。旧项目沿用已经登记的实际位置。[导出方法与缺表处理](skills/b2b-seo-local-market/references/collection.md)

## 第四步　核对数据，确认一份工作台

```text
用 $b2b-seo-local-market 打开原表，按种子查覆盖，按同行逐家查 03 和 04。
区分缺表、有证据的零结果和待核项。先列出要补的文件，再用已有证据规划德国站。
对照英文站交接清单，标出各页保留、调整或暂缓的原因。交付一份工作台供我确认。
```

在工作台分别选择「要建」和「做 SEO」。选好后确认采用版，建站和 On-page 都从同一版接续。[交接与逐页取舍](skills/b2b-seo-local-market/references/handoff.md)

WordPress 建站另需已安装的 Builder 和 Setup 单语扩展。先在目标站用原生德语做好分类、型号和询盘样板，回读前台文字、按钮和收件情况。安装本 Skill 不会创建网站、部署或发信。
