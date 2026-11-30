# OCA Tier Validation 19.0 技术核验

核验日期：2026-11-23。范围：上游一手源码、manifest、测试定义；未连接数据库，未安装模块，未执行上游测试。本文的“具备”指源码存在对应机制，不代表已在雅博 OCB 环境验证通过。

后续主代理验证补记：同日已在独立本地测试库完成 base_tier_validation 安装和上游测试，Odoo tests.result 为83项、0失败/0错误，其中 HttpCase 内的审批组件 HOOT 为5项/14断言通过。此结果不替代下文直接RPC等适配器安全验收。详细命令、日志位置、模块及模型设计见 [公共模块实施方案](../../../yabo_platform/common_addons/docs/workflow-platform-plan.md)。

## 1. 仓库与版本基线

需求给出的 `https://github.com/OCA/tier-validation/tree/19.0` 真实存在。通过 GitHub 官方 API 查询仓库、19.0 分支及目录，再下载固定提交的源码核验。不要沿用旧教程把这些模块加入 `OCA/server-ux`：此次读取的 server-ux 19.0 根目录没有这些模块。

- [19.0 分支 API](https://api.github.com/repos/OCA/tier-validation/branches/19.0)
- [固定提交 b6e4e43e43f9d47d77c5eb4f79802286eb642087](https://github.com/OCA/tier-validation/commit/b6e4e43e43f9d47d77c5eb4f79802286eb642087)，提交时间 2026-11-21T11:18:49Z。
- [固定提交完整目录](https://api.github.com/repos/OCA/tier-validation/git/trees/b6e4e43e43f9d47d77c5eb4f79802286eb642087?recursive=1)

| 模块 | manifest 版本 | 依赖 | 上游成熟度 | 建议 |
| --- | --- | --- | --- | --- |
| base_tier_validation | 19.0.1.8.0 | mail | Mature | 审批适配器基础依赖 |
| base_tier_validation_board | 19.0.1.0.1 | base_tier_validation、spreadsheet_dashboard | Beta | 可选，不作为统一待办的依赖 |
| base_tier_validation_forward | 19.0.1.2.2 | base_tier_validation | Alpha | 阶段四按转交需求单独验证后选用 |
| base_tier_validation_server_action | 19.0.1.1.0 | base_tier_validation | Beta | 不作为首版依赖，见安全边界 |

以上四者 manifest 均为 `installable=True`、`license=AGPL-3`，不是 Odoo Enterprise 模块。版本和成熟度是上游声明，并非本项目测试结论。

来源：[base manifest](https://github.com/OCA/tier-validation/blob/b6e4e43e43f9d47d77c5eb4f79802286eb642087/base_tier_validation/__manifest__.py)、[board manifest](https://github.com/OCA/tier-validation/blob/b6e4e43e43f9d47d77c5eb4f79802286eb642087/base_tier_validation_board/__manifest__.py)、[forward manifest](https://github.com/OCA/tier-validation/blob/b6e4e43e43f9d47d77c5eb4f79802286eb642087/base_tier_validation_forward/__manifest__.py)、[server action manifest](https://github.com/OCA/tier-validation/blob/b6e4e43e43f9d47d77c5eb4f79802286eb642087/base_tier_validation_server_action/__manifest__.py)。

## 2. 抽象与扩展机制

`models.AbstractModel` 的 `tier.validation` 混入待审批记录；默认 `_state_field='state'`、`_state_from=['draft']`、`_state_to=['confirmed']`、`_cancel_state='cancel'`，并配置公司字段和自动表单注入。`tier.definition._get_tier_validation_model_names()` 默认空列表，业务适配器继承该方法追加允许模型。

`tier.definition` 保存模型、条件域、人员/组/字段、顺序、公司和通知策略；`tier.review` 通过 `model + res_id` 指向被审批记录，保存审批状态、人员、意见及时间。`review_ids` 不是指向任意 Odoo 业务模型的 Many2one 外键，不能假设数据库会保证目标存在或检查其访问权限。

来源：[抽象模型](https://github.com/OCA/tier-validation/blob/b6e4e43e43f9d47d77c5eb4f79802286eb642087/base_tier_validation/models/tier_validation.py)、[定义模型](https://github.com/OCA/tier-validation/blob/b6e4e43e43f9d47d77c5eb4f79802286eb642087/base_tier_validation/models/tier_definition.py)、[审批记录](https://github.com/OCA/tier-validation/blob/b6e4e43e43f9d47d77c5eb4f79802286eb642087/base_tier_validation/models/tier_review.py)。

`purchase_tier_validation` 通过 `_inherit=['purchase.order','tier.validation']` 和业务状态映射接入，证明该机制面向具体记录状态转换；它没有实现独立通用流程图。当前 19.0 根目录还包括 sale、partner、stock picking、account move、expense 等业务适配目录；本次未逐一运行或审查这些适配。

来源：[采购适配](https://github.com/OCA/tier-validation/blob/b6e4e43e43f9d47d77c5eb4f79802286eb642087/purchase_tier_validation/models/purchase_order.py)。

## 3. 能力核验与语义边界

| 能力 | 源码机制与限制 |
| --- | --- |
| 指定人员 | `review_type='individual'` 与 reviewer_id |
| 用户组 | `review_type='group'`，组成员形成候选 reviewer_ids；同一 review 任一候选人通过即 approved，不等于全组逐人会签 |
| 动态审批人 | `review_type='field'`，关联记录字段关系须为 res.users 或 res.groups；非任意 Python 表达式 |
| 顺序审批 | approve_sequence、sequence、_get_sequences_to_approve()、_update_review_status()；混合同人跳过配置需要专项回归 |
| 通过与拒绝 | validate_tier() / reject_tier()，内部 _validate_tier() / _rejected_tier() 过滤当前用户；非审批人可能得到无变化而非抛错，适配器应明确错误行为 |
| 意见 | has_comment、comment.wizard、tier.review.comment；不能直接相信客户端传来的 review_ids |
| 多级整体通过 | _compute_validation_status() 要求所有 review 状态均属于 validated states；任一 rejected 导致 rejected |
| 会签/或签 | “多条 review 全过”可作为会签构建基础；“单 review 多候选任一人通过”近似或签。百分比、票数阈值、整个审批节点任一通过即结束剩余 review 需自行实现和测试 |
| 通知与提醒 | 创建/待办/通过/拒绝/重启通知开关，notify_reminder_delay 与 cron；单候选且模型有 activity_ids 时可创建活动 |
| 防自审 | exclude_requester 从 reviewer pool 中去除 requested_by，需在流程配置侧显式选择 |
| 转交 | forward 扩展创建同 sequence 的新 review，旧 review 标记 forwarded；不是任意流程节点跳转 |
| 重新审批 | restart_validation() 在允许起始状态删除已有 review；不符合工作流历史不可删除的审计要求，需独立追加日志 |
| 并行分支/汇合、循环、退回节点 | 不在基础 tier 模型的流程图语义中，自研执行引擎负责 |
| 撤回、流程版本冻结、故障恢复 | 不能由 restart 或审批记录状态替代，必须由工作流平台定义并实现 |

来源：[tier_definition.py](https://github.com/OCA/tier-validation/blob/b6e4e43e43f9d47d77c5eb4f79802286eb642087/base_tier_validation/models/tier_definition.py)、[tier_review.py](https://github.com/OCA/tier-validation/blob/b6e4e43e43f9d47d77c5eb4f79802286eb642087/base_tier_validation/models/tier_review.py)、[tier_validation.py](https://github.com/OCA/tier-validation/blob/b6e4e43e43f9d47d77c5eb4f79802286eb642087/base_tier_validation/models/tier_validation.py)、[转交向导](https://github.com/OCA/tier-validation/blob/b6e4e43e43f9d47d77c5eb4f79802286eb642087/base_tier_validation_forward/wizard/forward_wizard.py)。

## 4. 权限、自动动作与审计风险

以下为静态发现，尚未执行攻击复现，不能表述为已验证的生产漏洞。

1. 基础 ACL 对 `base.group_user` 开放 `tier.review` 的 read/write/create/unlink；基础记录规则只按公司过滤。当前 `tier.review.write()` 仅处理 pending 时间，未见基于当前审批人限制 status 直接写入的逻辑。即使 validate_tier() 过滤 reviewer，也不能据此宣称直接 ORM/RPC 写入安全。适配器必须保护属于 workflow 审批的 review，覆盖伪造 status、reviewer、model/res_id、定义关系及删除。
2. `comment.wizard.add_comment()` 使用客户端可提供的 res_model/res_id/review_ids 写评论，再调用内部审批方法；接入前必须测试伪造向导参数、跨文档评论、越级审批。
3. 基础公司规则不等于原业务文档的 ACL/记录规则。board 扩展的 `_search()` 增加按原文档可读性筛选，但适配器的每个写操作仍须检查流程公司、节点候选人和原业务文档访问权限。
4. server_action 扩展 `_server_action_tier()` 对配置的 ir.actions.server 执行 `sudo().run()`，超出需求中的注册/白名单动作边界；其实现会扫描已经 approved/rejected 的 review，也不能直接当作“一次且仅一次”业务副作用保证。首版不用该模块。
5. restart 删除审批 review；独立执行日志应在审批时追加 actor、原状态、新状态、意见及业务引用，避免依赖可被删改的 review 充当唯一审计源。
6. 当前读取的基础审批方法没有面向本项目流程实例/节点的唯一执行键和显式行锁。工作流层必须提供事务内锁、幂等键及重复回调保护，不能推断 OCA 已解决通用流程并发推进。

来源：[ACL](https://github.com/OCA/tier-validation/blob/b6e4e43e43f9d47d77c5eb4f79802286eb642087/base_tier_validation/security/ir.model.access.csv)、[公司规则](https://github.com/OCA/tier-validation/blob/b6e4e43e43f9d47d77c5eb4f79802286eb642087/base_tier_validation/security/tier_validation_security.xml)、[意见向导](https://github.com/OCA/tier-validation/blob/b6e4e43e43f9d47d77c5eb4f79802286eb642087/base_tier_validation/wizard/comment_wizard.py)、[board 访问筛选](https://github.com/OCA/tier-validation/blob/b6e4e43e43f9d47d77c5eb4f79802286eb642087/base_tier_validation_board/models/tier_review.py)、[服务端动作实现](https://github.com/OCA/tier-validation/blob/b6e4e43e43f9d47d77c5eb4f79802286eb642087/base_tier_validation_server_action/models/tier_validation.py)。

## 5. 适配建议（待实施设计）

目录与命名遵守已确认约定：上游固定提交放 `external_addons/tier-validation/`；`common_addons/workflow_tier_validation/` 为自研可选适配器，依赖 workflow_core 与 base_tier_validation；核心不依赖 OCA。自研模型使用 workflow.*，新业务表和显式关系表使用 `abt_workflow_` 前缀，上游 OCA 表保持原名。

建议为每次审批节点激活创建独立 `workflow.approval` 聚合记录，显式 `_table='abt_workflow_approval'`，继承 `tier.validation` 并关联 workflow.node.instance。不要把 tier.validation 混入整个 workflow.instance：同一实例可能有多个并发或再次激活的审批节点，直接混入实例会混合 review_ids、状态和重启逻辑。

建议步骤：

1. 发布版本冻结审批配置；激活审批节点时，根据该版本创建或选择不再修改的 tier.definition 快照，避免编辑通用 tier 定义反向改变在途审批的 related 字段。每条定义只匹配本审批聚合记录/版本，禁止所有 workflow.approval 共享无边界的模型级定义。
2. `_get_tier_validation_model_names()` 注册 workflow.approval，配置其 `_state_from/_state_to`；将 snapshot 用户/用户组映射为显式字段或受控 definition，不执行管理员输入的 Python。
3. 请求审批时，在工作流事务内锁住实例/节点，调用 request_validation() 并保存 review 与节点关系，防止重复创建。候选人必须具备实际文档访问权限。
4. 通过当前用户身份调用审批入口，不用 sudo 绕过审批权；拦截伪造直接写入，拒绝非候选人和非当前审批级次。方法返回评论向导时走验证后的原生向导或安全服务入口。
5. 用适配器扩展 `_validate_tier()` / `_rejected_tier()` / forward 必要钩子，super 完成后重新读取聚合 validation_status；只有首次从等待态到最终结果才通知工作流推进。统一回调按节点激活 id + 结果做幂等处理。
6. 拒绝、取消、转交和重新申请分别记录新事件；重新激活审批节点创建新 activation 与审批聚合，不覆盖之前审计。
7. 自动业务动作由 workflow_core 维护白名单 registry；审批完成只发送受控结果，实际业务动作经适配器调用原生业务方法。

此方案是在核验模型结构后提出的设计推断，尚未建立或安装相应模型，也未确认最终字段清单。

## 6. 阶段三验收与未验证事项

必须在隔离本地测试数据库执行，而非 remote 开发模式或生产库：

- 上游 base 测试和自研审批适配器测试；原生 Odoo 19 环境安装/升级；资源编译和前端组件兼容。
- 双级审批、错误级次、相同人连续多级、组内任意一人、动态字段空值/跨公司/组成员变化。
- 通过、拒绝、评论向导、转交，原始单据无 read 权限者和非候选人全部拒绝。
- 直接 RPC 对 tier.review 的 create/write/unlink、伪造向导 review_ids、篡改定义模型/目标记录等失败路径。
- 两个数据库连接并发 request/approve/reject；重复提交/重复回调只推进一次；副作用失败事务回滚后可安全重试。
- 修改流程草稿及 tier 规则不影响已发布版本/在途实例；跨公司不可见；删除/重启不丢审计。

上游已有 [访问控制测试](https://github.com/OCA/tier-validation/blob/b6e4e43e43f9d47d77c5eb4f79802286eb642087/base_tier_validation/tests/test_tier_validation_access.py) 仅证明其编写了 portal/public 读访问禁止的测试，不可替代上述本项目验收。上游 [ROADMAP](https://github.com/OCA/tier-validation/blob/b6e4e43e43f9d47d77c5eb4f79802286eb642087/base_tier_validation/readme/ROADMAP.md) 仍记录顺序审批 can_review 与 systray 一致性问题；本提交已有相关改进，仍须实测而不能仅以文档或声明判定修复完成。

许可证方面：采用上述 OCA 适配器时按 AGPL-3 约束组织源码和分发；自研适配器建议同为 AGPL-3。核心许可证应与项目发布方式一致，不能据前端 MIT 许可证推断整个系统不受后端许可证约束。正式交付时保留完整许可证和版权声明。
