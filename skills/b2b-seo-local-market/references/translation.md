# 在独立目标站逐批译出网站 A

## 先确定能读到什么

在英文站完成交接，列出所有有效页与公共内容的来源范围和总数。核对站点地图、分页目录、后台记录、产品与分类、应用、下载、文章、导航、模板、主题选项和表单。只取获准复用的内容和结构。缺后台、源文件、付费素材许可或版本不符时，先处理能核实部分，记录覆盖缺口，不能声称完整继承。已有翻译按来源 ID 核对后接续。原站保持只读。

在已登记四个目录的目标项目准备隔离预览。WordPress 走 Builder 的单语 Setup，先确认实际站点、独立数据库、语言和内容模型，再交 Content 逐项保存。先装好允许复用的主题模板、字段结构与媒体，再绑定分类、父页、正文、关联项和导航。只拿到网址时按公开内容重建可核实部分，不能承诺还原后台或专有模板。静态站走源码和离线预览，不能伪造 WordPress 回执。关闭真实发信、统计和外部写入，预览限制访问，保留禁止索引。已有目标站先读原记录和人工修订，避免重新初始化。

## Codex 负责翻译

1. 从企业资料、型号表和目标语行业表达建立术语表，记英文、目标语、含义、来源、适用范围、锁定项。用一个类目、型号、询盘路径试译，复核术语及格式后继续全部有效内容。术语暂不代表搜索需求。
2. 逐页翻译标题、摘要、模块、规格、图片说明、下载说明、基础 SEO 元数据和可本地化的 slug。公共内容另记，包括页头页脚、移动菜单、表单标签与校验、成功提示、邮件、筛选、空状态和错误页。保留代码、变量、短代码、标识符和结构。数值、单位、认证与服务范围逐项对证，地区专属内容单列待核。核准格式转换后重读原值。不能照抄不适用的价格或承诺。
3. 按稳定来源 ID 关联目标记录。分批保存可编辑原文，有回执先重开，写入结果未知时先核实，已有人工修改先对照。模型翻译和 Builder 写入由 Codex 完成，下面脚本仅比较清单与快照，不调用翻译服务或改站。
4. 每批从后台重新读取字段，同时从目标预览重新提取字段。只记录实际内容，不能拿拟稿代填。将站内链接、面包屑、图片、附件和按钮映射至目标记录。对照清单逐页核验，关闭浏览器翻译，复查桌面、手机、表单和语言残留。核实能打开的预览与可编辑记录后才把 A 交给融合。临时网址、英文源站和正式域分别保留。

## 可复用的逐项检查

在目标根目录用已完成的 `market.py init` 登记。Codex 将只读来源整理到本项目的 `英文内容.json`。以下为模拟节选。生产数据使用 `real`，`site_url` 填与最终工作台一致的目标根，`preview_url` 填实际预览根。英文、预览和目标根使用无参数的完整地址。仅本地文件的课堂示例用模拟网址作标识，另在浏览器核验真实离线文件。示例不访问 .example。

```json
{
  "market":"DE","language":"de","mode":"simulation",
  "english_url":"https://en.example/","site_url":"https://de.example/","preview_url":"https://preview.example/",
  "glossary":{"Operating weight":"Betriebsgewicht"},
  "items":[
    {"id":"E02","kind":"page","url":"https://en.example/demo-a/","fields":{"model":"DEMO-A","weight":"Operating weight"},"locked":{"model":"DEMO-A"}},
    {"id":"NAV","kind":"shared","url":"https://en.example/","fields":{"contact":"Request a Quote"}},
    {"id":"US","kind":"page","url":"https://en.example/us-service/","hold_reason":"服务仅在原市场提供，留档待核"}
  ]
}
```

所有字段先由 Codex 拆成非空的扁平文本。`locked` 指定某字段需保留的原始字串，型号等宜单设字段。默认所有字段均核前台。只需后台核验的内容用 `visible` 显式列出要比对的前台键，其余另按原始位置验收。例如保存为邮件模版的 shared 项可用空列表。每个页面至少核一个可见键。

```sh
python3 "<本Skill>/scripts/translation.py" --source 英文内容.json --limit 10 --out 第01批.json
python3 "<本Skill>/scripts/translation.py" --source 英文内容.json --progress 翻译进度.json --out A-复查02.json
```

第一次从 `batch` 领取未译字段，按 `id` 和本批实际 `fingerprint` 更新 `翻译进度.json`。以后每次都传同一份进度，逐次使用新的报告名。进度示意如下，实际须补全所有来源。

```json
{"items":[{"id":"E02","fingerprint":"填入脚本生成的本条指纹","values":{"model":"DEMO-A","weight":"Betriebsgewicht"},"record":"product:21","url":"https://preview.example/demo-a/","backend":{"model":"DEMO-A","weight":"Betriebsgewicht"},"frontend":{"model":"DEMO-A","weight":"Betriebsgewicht"},"reviewed":true}]}
```

- `values` 是目标稿，`backend` 和 `frontend` 是同一记录两次独立回读，按字段提取可比较的可见文本，HTML 原件留在证据目录。`reviewed` 只在核过语义、数字和适用范围后标真。静态练习用目标文件标识与源文件回读，注明模拟。检查脚本不验证资料是真实世界的回读。
- 暂无译稿列入 `batch`。`save_preview` 才需要首次保存。`write_unknown:true`、`reconcile_write`、`manual_conflict`、`source_changed`、锁定值变化或回读不一致均先复核，不能自动覆盖。源文改变后只重新核实受影响条目，按新指纹更新。手动保留旧记录和差异。暂停再开时同时使用来源和进度，不能把空批次当作完成。
- 退出码 1 有待办，2 为输入或边界错误，0 表示已提交的可译条目和公共项通过字段对照。`coverage` 分开列页面和公共项。`ready` 只表示可处理范围通过，可能仍有 `held_ids`。逐一解释暂缓原因及影响，确认排除范围后才继续。`complete` 还要求清单没有暂缓。两个值都不证明源清单齐全或真实收件成功。按页型对照英文总数、真实预览和缺项，确认后沿用报告作为 A。不得将 A 标为最终 SEO、已上线或已收件。已有项目缺少自动登记时按同样字段人工核实，不强行初始化。
