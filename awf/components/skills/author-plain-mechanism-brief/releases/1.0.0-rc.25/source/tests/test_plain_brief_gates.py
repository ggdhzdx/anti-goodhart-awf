#!/usr/bin/env python3
"""Cross-domain unit and regression tests for skill.author-plain-mechanism-brief@1.0.0-rc.7."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

from docx import Document
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import plain_brief_blind_reader as pbbr  # noqa: E402
import plain_brief_evidence_gates as pbeg  # noqa: E402
import plain_brief_gates as pbg  # noqa: E402
import plain_brief_reconciliation_and_convergence as pbrc  # noqa: E402
import heterogeneous_final_review as hfr  # noqa: E402

TEST_MW_3L = 315.34
TEST_MW_WRONG_3N = 223.23
TEST_SCALE_20_MMOL = 20.0
TEST_YIELD_91 = 0.91
TEST_MASS_5_7_G = 5.7
TEST_TOL_3_PCT = 0.03
TEST_TOL_1_PCT = 0.01
TEST_DIFF_CM2 = 1.6e-5
TEST_RATE_K_MS = 1.0e4
TEST_BULK_C_M = 0.2
TEST_MU_0_90_UM = 0.90
TEST_MU_WRONG_0_028_UM = 0.028
TEST_DG_1_45_KCAL = 1.45
TEST_BOLTZ_92_PCT = 92.0
TEST_CHECKS_FOUR = 4
TEST_ROUNDS_THREE = 3


class TestPlainBriefGatesRc4(unittest.TestCase):
    def test_cross_domain_regimes_lexicon_and_intuition_jargon(self) -> None:
        catalysis_intuition = [
            "物理解释：如果活性位点把中间产物咬得太死、迟迟不肯松手腾位，后续反应物就挤不进来，只能绕开台阶降低反应能垒。",
        ]
        self.assertTrue(pbg.audit_intuition_paragraph_jargon_density(catalysis_intuition)["intuition_plainness_valid"])
        self.assertTrue(
            pbg.audit_banned_and_misconception_lexicon(
                ["电催化反应表面在水膜双电层下通过吸附调节反应路径。"],
                system_regime="heterogeneous_electrocatalysis",
            )["lexicon_clean"]
        )

        with self.assertRaises(ValueError):
            pbg.audit_intuition_paragraph_jargon_density(
                ["物理解释：通过 CP2K 计算 Bader 电荷转移与投影态密度变化。"]
            )
        with self.assertRaises(ValueError):
            pbg.audit_banned_and_misconception_lexicon(
                ["气相孤立单分子能垒直接等同电极过电势。"],
                system_regime="heterogeneous_electrocatalysis",
            )
        with self.assertRaises(ValueError):
            pbg.audit_banned_and_misconception_lexicon(
                ["该材料存在显著串扰并发生能隙收窄。"],
                system_regime="general_scientific",
            )

    def test_acronym_onboarding_table_units_and_semantics_ledger(self) -> None:
        cat_blocks = [
            "在二氧化碳电还原反应（简称 CO2RR）中，自组装单分子层（简称 SAM）覆盖氧化铟锡电极（简称 ITO）以调节界面功函数（简称 WF）。",
            "表 1 显示吸附能与过电势随 SAM 覆盖度增加而呈规律变化，未引入自由分子对照假象。",
        ]
        acr = pbg.audit_first_use_acronym_onboarding(cat_blocks)
        self.assertTrue(acr["acronym_onboarding_valid"])
        self.assertIn("SAM", acr["onboarded_acronyms"])
        self.assertIn("ITO", acr["onboarded_acronyms"])

        # Project-specific tokens like BT are no longer globally exempt by default
        with self.assertRaises(ValueError):
            pbg.audit_first_use_acronym_onboarding(["实验对比样品 BT 与对照样差异明显。"])
        self.assertTrue(
            pbg.audit_first_use_acronym_onboarding(["实验对比样品 BT 与对照样差异明显。"], extra_exempt=("BT",))["acronym_onboarding_valid"]
        )
        with self.assertRaises(ValueError):
            pbg.audit_first_use_acronym_onboarding(["使用 VASP 计算表面吸附能。"])

        self.assertTrue(
            pbg.audit_table_header_units([["催化剂", "过电势 η (V)", "吸附能 ΔG (eV)", "接触率", "p 检验"]])["table_header_units_valid"]
        )
        with self.assertRaises(ValueError):
            pbg.audit_table_header_units([["催化剂", "核–翼浪费复合 VAD", "吸附能 (eV)"]])

        sem_ledger = [
            {
                "artifact_key": "net_ion_contraction_A",
                "physical_definition": "二聚体带电弛豫后两芳香平面间的垂直层间距变化量",
                "plain_label_in_doc": "层间距微调",
                "estimator_or_state_qualifier": "15 Å 环境笼含弛豫绝热二聚体态",
            },
            {
                "artifact_key": "eps_inf_core_CM_DFT",
                "physical_definition": "由单分子各向同性极化率按 Clausius-Mossotti 关系折算的高频电子介电常数",
                "plain_label_in_doc": "高分子密度极化折算高频介电项",
                "estimator_or_state_qualifier": "单分子DFT极化率与固态密度换算",
            },
        ]
        blocks_with_labels = ["表 4 报告了层间距微调 (Å) 以及高分子密度极化折算高频介电项的对比数值。"]
        self.assertTrue(pbg.audit_observable_semantics_ledger(sem_ledger, blocks_with_labels)["semantics_ledger_valid"])

        colliding_ledger = [
            {**sem_ledger[0], "plain_label_in_doc": "层间距微调"},
            {**sem_ledger[1], "artifact_key": "eps_inf_step1_additive", "plain_label_in_doc": "层间距微调"},
        ]
        with self.assertRaises(ValueError):
            pbg.audit_observable_semantics_ledger(colliding_ledger, blocks_with_labels)

    def test_cross_domain_docx_q4_q5_blind_reader_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            docx_path = tmp_dir / "sam_perovskite_brief_v1.docx"
            doc = Document()
            doc.add_paragraph("1. 埋底界面里的真实物理图像")
            doc.add_paragraph(
                "本工作研究自组装单分子层（简称 SAM）锚定在氧化铟锡电极（简称 ITO）表面后，如何改变钙钛矿埋底界面的空穴抽取效率。"
            )
            doc.add_paragraph(
                "物理解释：如果把单分子层比作在凹凸坑洼上铺好并咬紧的一排伞阵，伞柄锚牢就能挡住界面漏电、还能把能级台阶顺手拉平。"
            )
            doc.add_paragraph(
                "计算证据：紧实单层使界面功函数变化提升 +0.38 eV，锚定吸附结合能达到 -1.62 eV，界面漏电通道缩减 64.0%。"
            )
            tbl = doc.add_table(rows=2, cols=3)
            tbl.rows[0].cells[0].text = "修饰分子"
            tbl.rows[0].cells[1].text = "功函数移动 ΔΦ (eV)"
            tbl.rows[0].cells[2].text = "界面锚定覆盖度"
            tbl.rows[1].cells[0].text = "Me-4PACz"
            tbl.rows[1].cells[1].text = "+0.38"
            tbl.rows[1].cells[2].text = "92.5%"

            doc.add_paragraph("2. 模型适用范围与后续验证边界")
            doc.add_paragraph("1. 当前静态界面模型尚未直接模拟长期工作光照下的离子迁移与器件衰减寿命曲线。")
            doc.add_paragraph("2. 后续尚需把实际涂膜结晶形态与稳态瞬态光电表征参数一并补齐对照。")

            doc.add_paragraph("附录：第一性原理计算方法参数")
            doc.add_paragraph("采用 CP2K 2026.2 PBE-D3(BJ)/DZVP-MOLOPT 与 MACE-MPA-0 预筛构型。")
            p_eq = doc.add_paragraph()
            p_eq._p.append(
                parse_xml(f'<m:oMathPara {nsdecls("m")}><m:oMath><m:r><m:t>E</m:t></m:r></m:oMath></m:oMathPara>')
            )
            doc.save(docx_path)

            ext = pbbr.extract_appendix_blinded_main_body(docx_path)
            self.assertNotIn("CP2K", ext["blinded_main_text"])
            prompt = pbbr.build_neutral_blind_reader_prompt(
                ext["blinded_main_text"],
                ext["blinded_main_sha256"],
                domain_persona="perovskite_and_interfaces",
            )
            self.assertIn("自组装单分子层与器件界面", prompt)
            self.assertTrue(pbbr.verify_blind_prompt_neutrality(prompt, ("Me-4PACz 功函数精确答案不应泄露",))["prompt_neutral"])

            commitments = {
                "system_regime": "solid_solid_buried_interface",
                "in_scope_acronyms": ["SAM", "ITO"],
                "in_scope_domain_terms": [],
                "required_regime_anchors": ["SAM", "ITO", "钙钛矿"],
                "storyline_anchors": ["功函数", "锚定"],
                "design_direction_anchors": ["覆盖度"],
                "declared_scope_anchors": ["离子迁移", "衰减寿命"],
                "forbidden_in_picture": ["孤立气相偶极直接等同埋底界面功函数移动"],
                "forbidden_prompt_leaks": ["这是不该出现的标准答案文本"],
            }
            receipt = {
                "reviewer_isolation_mode": "ISOLATED_ZERO_CONTEXT_SUBAGENT",
                "saw_appendix": False,
                "saw_raw_logs": False,
                "blinded_main_sha256": ext["blinded_main_sha256"],
                "blind_prompt_sent": prompt,
                "q1_reconstructed_physical_picture": "在氧化铟锡 ITO 与钙钛矿之间的埋底界面上，SAM 分子层铺展开并牢固锚定界面位点，通过偶极阵列平缓调节功函数并阻挡界面复合漏电。",
                "q2_storyline_causal_summaries": [
                    "高密度锚定显著抬升埋底界面功函数变化 +0.38 eV，改善空穴抽取。",
                    "牢固多齿锚定使结合能达到 -1.62 eV，压缩 64.0% 的界面漏电通道。",
                ],
                "q3_actionable_experimental_design_rule": "提高 SAM 在 ITO 表面的有效锚定覆盖度与铺展均匀性，并保持末端钝化基团不留裸露缺陷。",
                "q4_unexplained_jargon_or_contradictions_or_hidden_leaps": [],
                "q5_recognized_open_scope_boundaries": [
                    "当前静态界面模型尚未直接模拟长期工作光照下的离子迁移与器件衰减寿命曲线。"
                ],
            }
            analogy_ledger = [
                {
                    "analogy_bridge": "把单分子层比作在基底坑洼上锚牢的一排伞阵，既拉平电势台阶又挡住漏电通路。",
                    "observable_mapping": "功函数偏移升至 +0.38 eV，同时吸附结合能加深至 -1.62 eV。",
                    "breakdown_boundary": "一旦锚定过密反而发生分子堆叠倒伏，该理想伞阵图像便会失效。",
                },
                {
                    "analogy_bridge": "铺满活性位点好比补齐墙缝，避免下层钙钛矿直接贴上裸露电极。",
                    "observable_mapping": "界面漏电通道降低 64.0% 且有效覆盖度升至 92.5%。",
                    "breakdown_boundary": "仅靠静态覆盖度无法预测长期热应力下的离子迁移衰减。",
                },
            ]
            sem_ledger = [
                {
                    "artifact_key": "delta_phi_eV",
                    "physical_definition": "SAM 锚定修饰后 ITO 界面有效功函数变化量",
                    "plain_label_in_doc": "功函数移动 ΔΦ (eV)",
                    "estimator_or_state_qualifier": "静态紧实单层界面模型值",
                },
                {
                    "artifact_key": "sam_coverage_pct",
                    "physical_definition": "基底单位面积上成功成键锚定的 SAM 覆盖比例",
                    "plain_label_in_doc": "界面锚定覆盖度",
                    "estimator_or_state_qualifier": "MD 弛豫吸附密度统计",
                },
            ]

            c_path = tmp_dir / "commitments.json"
            r_path = tmp_dir / "receipt.json"
            a_path = tmp_dir / "analogy.json"
            s_path = tmp_dir / "semantics.json"
            c_path.write_text(json.dumps(commitments, ensure_ascii=False), encoding="utf-8")
            r_path.write_text(json.dumps(receipt, ensure_ascii=False), encoding="utf-8")
            a_path.write_text(json.dumps(analogy_ledger, ensure_ascii=False), encoding="utf-8")
            s_path.write_text(json.dumps(sem_ledger, ensure_ascii=False), encoding="utf-8")

            audit_res = pbg.audit_docx_plain_brief_file(
                docx_path,
                system_regime="solid_solid_buried_interface",
                analogy_ledger_path=a_path,
                semantics_ledger_path=s_path,
                blind_receipt_path=r_path,
                commitments_path=c_path,
            )
            self.assertTrue(audit_res["pass"], f"Expected cross-domain SAM audit to pass: {audit_res}")
            self.assertTrue(audit_res["blind_reader_verified"])
            self.assertEqual(audit_res["semantics_observables_verified"], 2)
            self.assertEqual(audit_res["boundary_items_checked"], 2)

            bad_receipt = {**receipt, "q4_unexplained_jargon_or_contradictions_or_hidden_leaps": ["表头漏单位"]}
            with self.assertRaises(ValueError):
                pbbr.audit_anti_collusion_blind_reader_receipt(bad_receipt, ext["blinded_main_sha256"], commitments)

            self.assertFalse(
                pbbr.has_affirmed_misconception("纯有机单组分薄膜（不存在两相宏观异质结界面）。", "异质结")
            )
            self.assertFalse(
                pbbr.has_affirmed_misconception("该体系并非孤立气相偶极直接等同埋底界面功函数移动。", "孤立气相偶极直接等同埋底界面功函数移动")
            )
            self.assertTrue(
                pbbr.has_affirmed_misconception("并非单分子气相，而是在异质结界面发生电荷分离。", "异质结")
            )
            negated_q1_receipt = {
                **receipt,
                "q1_reconstructed_physical_picture": (
                    "在 ITO 电极与钙钛矿之间的埋底界面上，SAM 分子层铺展开并锚定表面位点，"
                    "并非孤立气相偶极直接等同埋底界面功函数移动，而是密集阵列共同调制功函数。"
                ),
            }
            self.assertTrue(
                pbbr.audit_anti_collusion_blind_reader_receipt(
                    negated_q1_receipt, ext["blinded_main_sha256"], commitments
                )["blind_reader_verified"]
            )

    def test_project_scope_purity_and_zero_defensive_foil(self) -> None:
        olpl_blocks_bad = [
            "本研究关注单组分有机薄膜，并不存在有机太阳能电池（简称 OPV）里那种由两种不同材料各自聚成一相的双相界面。"
        ]
        # 1. Exact v4 offending sentence fails even without commitments (defensive foil + out-of-scope device)
        with self.assertRaises(ValueError):
            pbg.audit_project_scope_purity(olpl_blocks_bad, ["DTBT", "DMAC", "OPV"])

        # 2. Revision meta-commentary fails
        with self.assertRaises(ValueError):
            pbg.audit_project_scope_purity(
                ["遵照审稿意见，此处补充阐明本催化反应在双电层中的电子转移行为。"],
                ["CO2RR"],
                in_scope_acronyms=("CO2RR",),
                enforce_acronym_whitelist=True,
            )

        # 3. Catalysis brief dragging in unwhitelisted device/acronym fails
        with self.assertRaises(ValueError):
            pbg.audit_project_scope_purity(
                ["在二氧化碳电还原反应中，表面修饰改变了界面吸附能与反应能垒，锂离子电池中也有类似现象。"],
                ["CO2RR"],
                in_scope_acronyms=("CO2RR",),
                enforce_acronym_whitelist=True,
            )
        with self.assertRaises(ValueError):
            pbg.audit_project_scope_purity(
                ["在二氧化碳电还原反应（简称 CO2RR）中对比有机发光二极管（简称 OLED）的载流子注入表现。"],
                ["CO2RR", "OLED"],
                in_scope_acronyms=("CO2RR",),
                enforce_acronym_whitelist=True,
            )

        # 4. Positive neat-film description with whitelisted acronyms passes cleanly
        ok_olpl = pbg.audit_project_scope_purity(
            ["整张纯有机薄膜由同一种 DTBT 与 DMAC 对称分子堆积而成，通过成对核心深井暂存电子并测量 LUMO 与 EA。"],
            ["DTBT", "DMAC", "LUMO", "EA"],
            in_scope_acronyms=("DTBT", "DMAC", "BT"),
            enforce_acronym_whitelist=True,
        )
        self.assertTrue(ok_olpl["scope_purity_valid"])
        self.assertEqual(ok_olpl["scoped_acronyms_checked"], 4)

        # 5. Authentic OPV project declaring in-scope domain terms and acronyms passes
        ok_opv = pbg.audit_project_scope_purity(
            ["该有机光伏（简称 OPV）太阳能电池活性层在体异质结给–受体相分离网络中完成电荷传输。"],
            ["OPV", "P3HT", "PCBM"],
            in_scope_acronyms=("OPV", "P3HT", "PCBM"),
            in_scope_domain_terms=("有机光伏", "太阳能电池", "体异质结"),
            enforce_acronym_whitelist=True,
        )
        self.assertTrue(ok_opv["scope_purity_valid"])
        self.assertEqual(ok_opv["scoped_acronyms_checked"], 3)

    def test_scope_boundary_placement_and_itemization(self) -> None:
        # 1. Early Section 1 disclaimer wall fails closed
        early_disclaimer = [
            "1. 单组分固体膜场景与前沿轨道",
            "（注：请合作者先看清本研究的范围与边界——目前尚未直接求解初期激子解离动力学，下文如实注明。）",
            "2. 机理主线分析结果",
            "支链把连接苯环扭开并消除大聚集体，同时在室温下产生显著深井对比度。",
            "3. 模型适用范围与后续验证边界",
            "1. 初期激子跨分子解离速率尚待后续工作补充动力学计算验证。",
            "2. 宏观余辉衰减时间曲线尚待后续动力蒙特卡洛动力学模拟进一步核算。",
        ]
        with self.assertRaises(ValueError):
            pbg.audit_scope_boundary_placement_and_itemization(early_disclaimer)

        # 2. Boundary section placed before storyline sections fails closed
        misplaced_boundary = [
            "1. 本研究的模型适用范围与后续验证边界",
            "1. 初期激子跨分子解离速率尚待后续工作补充动力学计算验证。",
            "2. 宏观余辉衰减时间曲线尚待后续动力蒙特卡洛动力学模拟进一步核算。",
            "2. 机理主线分析结果",
            "支链把连接苯环扭开并消除大聚集体，同时在室温下产生显著深井对比度。",
        ]
        with self.assertRaises(ValueError):
            pbg.audit_scope_boundary_placement_and_itemization(misplaced_boundary)

        # 3. Un-itemized long prose paragraph in final boundary section fails closed
        wall_of_text_boundary = [
            "1. 单组分固体膜场景与前沿轨道",
            "整张薄膜由同一种对称有机分子堆积而成，在邻近分子局部接触位点发生电荷分离。",
            "2. 本研究的模型适用范围与后续验证边界",
            "本研究当前静态模型尚未直接求解激子跨分子解离动力学，也未拟合秒至分钟级余辉衰减时间曲线，此外 75% 统计三线态激子自旋演化及有限抽样快照样本量均属待完善范畴，并且实验定量表征数据仍有待实验端进一步汇编补充核对确认，全部边界写在同一大段里不编号。",
            "1. 上面大段已经合并说明这里仅放一条补充项用于检查长文本拦截效果。",
        ]
        with self.assertRaises(ValueError):
            pbg.audit_scope_boundary_placement_and_itemization(wall_of_text_boundary)

        # 4. Clean end-of-body itemized 1./2. boundary section passes cleanly
        clean_deferred = [
            "1. 单组分固体膜场景与前沿轨道",
            "整张薄膜由同一种对称有机分子堆积而成，通过成对核心深井锁住电子。",
            "2. 模型适用范围与后续验证边界",
            "1. 初期激子克服库仑束缚完成跨分子解离的过程尚待补充动力模拟。",
            "2. 宏观秒至分钟级衰减寿命曲线与三线态自旋演化有待后续进一步求解。",
        ]
        res = pbg.audit_scope_boundary_placement_and_itemization(clean_deferred)
        self.assertTrue(res["boundary_placement_valid"])
        self.assertEqual(res["boundary_items_count"], 2)


FIXTURE_MAX_PSPIN = 1.0259
FIXTURE_PRIMARY_PVAL = 0.0321
FIXTURE_TH_PH_DELTA = 24.7
FIXTURE_LUMO_PH_DELTA = 3.4
FIXTURE_HOMO_DELTA = 0.028
FIXTURE_HOMO_THRESH = 0.10


class TestEvidenceAdmissibilityAndHeterogeneousAuditRc8(unittest.TestCase):
    def test_admissibility_quarantine_subgroup_and_auditors_end_to_end(self) -> None:
        admissibility = [
            {
                "evidence_id": "cage_pe_qmmm_traps",
                "status": "ADMITTED",
                "state_and_geometry_qualified": True,
                "protocol_not_superseded": True,
                "electronic_artifact_free": True,
                "max_spin_participation": FIXTURE_MAX_PSPIN,
                "localized_polaron_claim": True,
                "signal_to_noise_qualified": True,
                "claim_role": "primary_directional",
                "p_value": FIXTURE_PRIMARY_PVAL,
                "main_body_anchor": "深井对比度 +106.9 meV",
            },
            {
                "evidence_id": "unrelaxed_snapshot_trimer",
                "status": "EXCLUDED",
                "state_and_geometry_qualified": False,
                "protocol_not_superseded": True,
                "electronic_artifact_free": False,
                "signal_to_noise_qualified": False,
                "exclusion_reason": "冻结 300 K 力场快照挖核未做几何优化，且缺 15 Å 可极化笼导致假性离域 (P_spin=2.0, p=0.43)。",
                "forbidden_main_tokens": ["三聚体", "-45.7 meV"],
                "quarantine_anchor": "三聚体冻结快照垂直单点检验",
            },
        ]
        good_main = [
            "1. 先看清分子骨架：第一层对比无支链与有支链，外侧扭角从 23.6° 升至 46.8° 且外溢减半；第二层在 C2/C4/C6 之间能级与扭角趋于平台。",
            "2.1 计算证据：深井对比度 +106.9 meV（p = 0.0321）。",
        ]
        good_app = [
            "附录 A：计算方法详情",
            "附录 D：未予准入正文的探索性计算与排除原因备案",
            "1. 三聚体冻结快照垂直单点检验：未做几何优化且 p = 0.43，已从正文剔除。",
        ]
        res_adm = pbeg.audit_evidence_admissibility_and_quarantine(
            admissibility, good_main, good_app, mode="collaborator_brief"
        )
        self.assertTrue(res_adm["admissibility_valid"])
        self.assertEqual(res_adm["admitted_count"], 1)
        self.assertEqual(res_adm["excluded_count"], 1)

        with self.assertRaises(ValueError):
            pbeg.audit_evidence_admissibility_and_quarantine(
                admissibility,
                good_main + ["此外三聚体平均变浅 -45.7 meV（诚实边界说明：暂未按同协议重算，仅作定性旁证）。"],
                good_app,
                mode="collaborator_brief",
            )
        with self.assertRaises(ValueError):
            pbeg.audit_evidence_admissibility_and_quarantine(
                admissibility, good_main, ["附录 A：方法学（缺少排除备案）"], mode="collaborator_brief"
            )
        # Journal manuscript mode forbids EXCLUDED tokens in manuscript appendix/SI and requires companion register
        self.assertTrue(
            pbeg.audit_evidence_admissibility_and_quarantine(
                admissibility,
                good_main,
                ["Supporting Note S1: PE-QM/MM workflow"],
                mode="journal_manuscript",
                companion_quarantine_text="# Excluded Register\n1. 三聚体冻结快照垂直单点检验: dropped.",
            )["admissibility_valid"]
        )
        with self.assertRaises(ValueError):
            pbeg.audit_evidence_admissibility_and_quarantine(
                admissibility,
                good_main,
                ["Note S1: 三聚体冻结快照"],
                mode="journal_manuscript",
                companion_quarantine_text="三聚体冻结快照垂直单点检验",
            )

        subgroups = [
            {
                "split_label": "无支链 vs 有支链 (Level 1)",
                "observables": [
                    {"name": "Th-Ph_deg", "max_abs_delta": FIXTURE_TH_PH_DELTA, "threshold": 5.0, "differs": True},
                    {"name": "LUMO_Ph_pct", "max_abs_delta": FIXTURE_LUMO_PH_DELTA, "threshold": 1.0, "differs": True},
                ],
                "forbidden_blanket_denials": ["排除了单分子差异"],
                "required_differentiation_anchor": "第一层对比无支链与有支链",
            },
            {
                "split_label": "C2 vs C4 vs C6 (Level 2)",
                "observables": [
                    {"name": "HOMO_eV", "max_abs_delta": FIXTURE_HOMO_DELTA, "threshold": FIXTURE_HOMO_THRESH, "differs": False},
                ],
                "plateau_anchor": "在 C2/C4/C6 之间能级与扭角趋于平台",
            },
        ]
        self.assertTrue(pbeg.audit_hierarchical_subgroup_contrasts(subgroups, good_main)["subgroup_contrasts_valid"])
        with self.assertRaises(ValueError):
            pbeg.audit_hierarchical_subgroup_contrasts(
                subgroups,
                ["计算证据排除了单分子差异。第一层对比无支链与有支链，在 C2/C4/C6 之间能级与扭角趋于平台。"],
            )

        sha_docx = "a" * 64
        sha_adm = "b" * 64
        good_rt = {
            "reviewer_isolation_mode": "ISOLATED_CODE_AND_DATA_AUDITOR",
            "saw_raw_scripts_and_csv": True,
            "docx_sha256": sha_docx,
            "admissibility_ledger_sha256": sha_adm,
            "scripts_inspected": ["step3.py", "build_v9.py"],
            "data_tables_inspected": ["s5d.json", "s5c.csv"],
            "audit_prompt_sent": "请仅依据随附的原始计算脚本、原始数据表与完整报告文本，逐条独立核查几何优化状态、协议一致性与统计显著性，并列出问题清单。",
            "unoptimized_or_protocol_mismatch_leaks": [],
            "subgroup_flattening_or_cross_section_contradictions": [],
            "unquarantined_or_laundered_excluded_evidence": [],
            "blocking_findings": [],
        }
        self.assertTrue(pbeg.audit_code_grounded_physics_redteam_receipt(good_rt, sha_docx, sha_adm)["physics_redteam_verified"])
        with self.assertRaises(ValueError):
            pbeg.audit_code_grounded_physics_redteam_receipt({**good_rt, "blocking_findings": ["trimer unrelaxed"]}, sha_docx, sha_adm)

        good_het = {
            "gemini_carbon_high": {
                "provider_family": "google_gemini",
                "session_or_request_id": "gem-req-01",
                "model": "4 Carbon",
                "thinking_level": "high",
                "complete": True,
                "saw_peer_review": False,
                "docx_sha256": sha_docx,
                "admissibility_ledger_sha256": sha_adm,
                "prompt_sent": "请独立阅读待审报告全文、证据准入台账与分层对比台账，严格审查物理机制论证、统计口径及异常数据隔离情况。",
                "blocking_findings": [],
            },
            "openai_codex": {
                "provider_family": "openai_codex",
                "session_or_request_id": "codex-req-01",
                "model": "gpt-6-astra",
                "sandbox": "read-only",
                "complete": True,
                "saw_peer_review": False,
                "docx_sha256": sha_docx,
                "admissibility_ledger_sha256": sha_adm,
                "prompt_sent": "请独立阅读待审报告全文、证据准入台账与分层对比台账，严格审查物理机制论证、统计口径及异常数据隔离情况。",
                "blocking_findings": [],
            },
        }
        self.assertTrue(pbeg.audit_heterogeneous_dual_final_review(good_het, sha_docx, sha_adm)["heterogeneous_dual_review_verified"])
        with self.assertRaises(ValueError):
            pbeg.audit_heterogeneous_dual_final_review(
                {**good_het, "gemini_carbon_high": {**good_het["gemini_carbon_high"], "model": "4 Argon"}},
                sha_docx,
                sha_adm,
            )

    def test_adaptive_lossless_chunker(self) -> None:
        blocks = [
            "第一段：" + "甲" * 120,
            "第二段：" + "乙" * 120,
            "第三段：" + "丙" * 120,
            "附录段：" + "丁" * 120,
        ]
        chunks = hfr._chunk_blocks_lossless(blocks, max_chars=260)
        self.assertGreaterEqual(len(chunks), 2)
        for ch in chunks:
            self.assertLessEqual(len(ch), 260)
        self.assertEqual("\n\n".join(chunks), "\n\n".join(blocks))
        oversized = ["X" * 350, "Y" * 40]
        ov_chunks = hfr._chunk_blocks_lossless(oversized, max_chars=200)
        for ch in ov_chunks:
            self.assertLessEqual(len(ch), 200)
        self.assertEqual("".join(ov_chunks).replace("\n\n", ""), "X" * 350 + "Y" * 40)

    def test_slim_admissibility_collect_guard_cache_and_precommit_split_retry(self) -> None:
        raw_adm = json.dumps(
            [
                {
                    "evidence_id": "e1",
                    "status": "EXCLUDED",
                    "exclusion_reason": "未优化快照",
                    "forbidden_main_tokens": ["三聚体"],
                    "quarantine_anchor": "三聚体备案",
                    "source_scripts": ["heavy_script_1.py", "heavy_script_2.py"],
                    "source_data": ["heavy_table_1.csv"],
                    "notes": "internal developer file notes",
                }
            ],
            ensure_ascii=False,
        )
        slimmed = hfr._slim_admissibility_for_prompt(raw_adm)
        self.assertIn("三聚体", slimmed)
        self.assertNotIn("heavy_script_1.py", slimmed)
        self.assertNotIn("heavy_table_1.csv", slimmed)

        # Smart collect guard: never collect when url is root /app or chat_persisted is False
        self.assertFalse(
            hfr._should_attempt_collect(
                {
                    "send_attempted": True,
                    "chat_persisted": False,
                    "error_subcode": "UPSTREAM_PRECOMMIT_300S_ABORT",
                    "url": "https://gemini.google.com/app",
                }
            )
        )
        self.assertFalse(
            hfr._should_attempt_collect({"send_attempted": True, "url": "https://gemini.google.com/app"})
        )
        self.assertTrue(
            hfr._should_attempt_collect(
                {"send_attempted": True, "url": "https://gemini.google.com/app/82d1e5dc09f62519"}
            )
        )

        # Safe unpersisted abort predicate: True only on send_attempted=False or verified UPSTREAM_PRECOMMIT_300S_ABORT
        self.assertTrue(
            hfr._is_safe_unpersisted_abort(
                {
                    "send_attempted": True,
                    "chat_persisted": False,
                    "error_subcode": "UPSTREAM_PRECOMMIT_300S_ABORT",
                    "url": "https://gemini.google.com/app",
                }
            )
        )
        self.assertFalse(
            hfr._is_safe_unpersisted_abort(
                {
                    "send_attempted": True,
                    "url": "https://gemini.google.com/app/82d1e5dc09f62519",
                }
            )
        )
        self.assertFalse(
            hfr._is_safe_unpersisted_abort({"send_attempted": True, "url": "https://gemini.google.com/app"})
        )

        # Extract JSON after AUDIT_RECEIPT_READY header + fenced block
        fenced_reply = (
            "AUDIT_RECEIPT_READY\n```json\n"
            '{"admissibility_and_quarantine_ok": true, "subgroup_differentiation_and_logic_ok": true, '
            '"domain_accuracy_and_clarity_notes": ["ok"], "blocking_findings": []}\n```'
        )
        parsed_reply = hfr._extract_json_object(fenced_reply)
        self.assertTrue(parsed_reply["admissibility_and_quarantine_ok"])

        # Per-part SHA256 checkpoint cache + automatic half-split retry on UPSTREAM_PRECOMMIT_300S_ABORT
        with tempfile.TemporaryDirectory() as td:
            cache_file = Path(td) / "review.gemini_parts_cache.json"
            docx_sha = "a" * 64
            adm_sha = "b" * 64
            ctx = {
                "docx_name": "demo.docx",
                "docx_sha": docx_sha,
                "adm_sha": adm_sha,
                "slim_adm": slimmed,
                "compact_sub": "[]",
            }
            c1 = ("第一段长文本：" + "甲" * 1000) + "\n\n" + ("第二段长文本：" + "乙" * 1000)
            c2 = "第三段独立分片：" + "丙" * 500
            specs = [
                {
                    "label": "1/2",
                    "chunk": c1,
                    "prompt": hfr._format_gemini_part_prompt("demo.docx", docx_sha, adm_sha, slimmed, "[]", c1, "1/2"),
                },
                {
                    "label": "2/2",
                    "chunk": c2,
                    "prompt": hfr._format_gemini_part_prompt("demo.docx", docx_sha, adm_sha, slimmed, "[]", c2, "2/2"),
                },
            ]
            calls: list[str] = []

            def fake_runner(prompt_txt: str, pid: str, node: str, timeout_s: int) -> tuple[dict[str, object], dict[str, object]]:
                calls.append(pid)
                if pid == "req-p1":
                    raise hfr.UnpersistedPrecommitAbortError(
                        pid,
                        {
                            "state": "PROVIDER_ERROR",
                            "complete": False,
                            "send_attempted": True,
                            "chat_persisted": False,
                            "error_subcode": "UPSTREAM_PRECOMMIT_300S_ABORT",
                            "url": "https://gemini.google.com/app",
                        },
                        "simulated 300s precommit abort",
                    )
                return (
                    {
                        "state": "COMPLETE",
                        "complete": True,
                        "model": "4 Carbon",
                        "thinking_level": "high",
                        "conversation_id": pid,
                    },
                    {
                        "admissibility_and_quarantine_ok": True,
                        "subgroup_differentiation_and_logic_ok": True,
                        "domain_accuracy_and_clarity_notes": [f"note-{pid}"],
                        "blocking_findings": [],
                    },
                )

            res1 = hfr._run_gemini_carbon_high(
                specs,
                ctx,
                "req",
                "node02",
                60,
                cache_path=cache_file,
                part_runner=fake_runner,
                cooldown_seconds=0,
            )
            self.assertTrue(res1["complete"])
            self.assertEqual(res1["unpersisted_precommit_split_retries"], 1)
            self.assertEqual(calls, ["req-p1", "req-p1s1", "req-p1s2", "req-p2"])
            self.assertTrue(cache_file.is_file())

            # Second run reuses p1s1, p1s2, and p2 directly from SHA256 cache with zero network calls
            calls.clear()
            res2 = hfr._run_gemini_carbon_high(
                specs,
                ctx,
                "req2",
                "node02",
                60,
                cache_path=cache_file,
                part_runner=fake_runner,
                cooldown_seconds=0,
            )
            self.assertEqual(res2["cached_parts_reused"], 3)
            self.assertEqual(calls, [])

            # Committed-session cumulative --continue-from runner omits ledger bloat on follow-ups
            cont_cache = Path(td) / "cont.gemini_parts_cache.json"
            cont_calls: list[tuple[str, object, bool]] = []

            def cont_runner(
                prompt_txt: str,
                pid: str,
                node: str,
                timeout_s: int,
                continue_from: str | None = None,
            ) -> tuple[dict[str, object], dict[str, object]]:
                cont_calls.append((pid, continue_from, "--- 证据准入台账 ---" in prompt_txt))
                return (
                    {
                        "state": "COMPLETE",
                        "complete": True,
                        "model": "4 Carbon",
                        "thinking_level": "high",
                        "conversation_id": "conv-p1",
                        "continue_from": continue_from,
                    },
                    {
                        "admissibility_and_quarantine_ok": True,
                        "subgroup_differentiation_and_logic_ok": True,
                        "domain_accuracy_and_clarity_notes": [f"cont-{pid}"],
                        "blocking_findings": [],
                    },
                )

            cont_specs = [
                {
                    "label": "1/2",
                    "chunk": c1,
                    "prompt": hfr._format_gemini_part_prompt("demo.docx", docx_sha, adm_sha, slimmed, "[]", c1, "1/2"),
                    "followup_prompt": hfr._format_gemini_followup_prompt("demo.docx", docx_sha, c1, "1/2"),
                },
                {
                    "label": "2/2",
                    "chunk": c2,
                    "prompt": hfr._format_gemini_part_prompt("demo.docx", docx_sha, adm_sha, slimmed, "[]", c2, "2/2"),
                    "followup_prompt": hfr._format_gemini_followup_prompt("demo.docx", docx_sha, c2, "2/2"),
                },
            ]
            res_cont = hfr._run_gemini_carbon_high(
                cont_specs,
                ctx,
                "creq",
                "node02",
                60,
                cache_path=cont_cache,
                part_runner=cont_runner,
                cooldown_seconds=0,
            )
            self.assertTrue(res_cont["complete"])
            self.assertEqual(cont_calls, [("creq-p1", None, True), ("creq-p2", "creq-p1", False)])
            matched_prefix, consumed = hfr._consume_cached_prefix_chunks(
                c1.split("\n\n") + [c2, "第四段新增：" + "戊" * 100],
                docx_sha,
                adm_sha,
                hfr._load_parts_cache(cont_cache, docx_sha, adm_sha),
                3500,
            )
            self.assertEqual(len(matched_prefix), 2)
            self.assertEqual(consumed, 3)
            packed_af = hfr._pack_anchor_then_followups(["首段锚点：" + "甲" * 400, "次段接续：" + "乙" * 1200], 950, 1750)
            self.assertEqual(len(packed_af), 2)
            self.assertLessEqual(len(packed_af[0]), 950)
            self.assertLessEqual(len(packed_af[1]), 1750)

    def test_three_tier_readability_and_anti_bloat_gates(self) -> None:
        clean_ov = [
            "内容提要：这份固体薄膜只由同一种对称有机发光分子堆成。从计算结果看，短支链 C2 成膜后不再聚成连片大堆，"
            "成对贴靠的母核比落单分子更能稳住电子，同时两头给体基团仍保留面对面接触传递空穴；无支链太挤而长支链太散或错位损耗升高。"
        ]
        ov_res = pbg.audit_executive_overview_plainness(clean_ov, require_overview=True)
        self.assertTrue(ov_res["executive_overview_valid"])
        self.assertTrue(ov_res["overview_present"])
        self.assertGreaterEqual(ov_res["overview_chars"], 80)

        self.assertFalse(pbg.audit_executive_overview_plainness([], require_overview=False)["overview_present"])
        with self.assertRaises(ValueError):
            pbg.audit_executive_overview_plainness([], require_overview=True)
        with self.assertRaises(ValueError):
            pbg.audit_executive_overview_plainness(["太短的导读说明句。"], require_overview=True)
        with self.assertRaises(ValueError):
            pbg.audit_executive_overview_plainness(["甲" * 1201], require_overview=True)
        with self.assertRaises(ValueError):
            pbg.audit_executive_overview_plainness([clean_ov[0] + " [简称 HOMO]"], require_overview=True)
        with self.assertRaises(ValueError):
            pbg.audit_executive_overview_plainness([clean_ov[0] + " Welch p = 0.032"], require_overview=True)

        clean_story = [
            "1. 分子结构与薄膜接触方式",
            "在单个分子内部，连接苯环被支链顶歪到约 48° 以后，给体与受体的轨道交叠明显减小（见图 1）。",
            "从图 1 上排与下排的轨道分布对比可以看出，连接苯环上的轨道占比降到 3.1%，紧贴母核相对落单分子的电子亲和能差达 +106.9 ± 47.4 meV（p = 0.032）。",
            "图 1. 五个分子的前线轨道空间分布对比。",
        ]
        nb_res = pbg.audit_narrative_anti_bloat_and_offloading(clean_story)
        self.assertTrue(nb_res["narrative_anti_bloat_valid"])
        self.assertEqual(nb_res["narrative_paragraphs_checked"], 2)

        with self.assertRaises(ValueError):
            pbg.audit_narrative_anti_bloat_and_offloading(["1. 仅标题无正文"])
        with self.assertRaises(ValueError):
            pbg.audit_narrative_anti_bloat_and_offloading(["分子堆积分析：" + "甲" * 651])
        with self.assertRaises(ValueError):
            pbg.audit_narrative_anti_bloat_and_offloading(["分子堆积分析：紧贴母核能量更低（" + "注" * 97 + "）。"])
        with self.assertRaises(ValueError):
            pbg.audit_narrative_anti_bloat_and_offloading(["分子堆积分析：能量更低 [简称 EA] 且稳定。"])
        with self.assertRaises(ValueError):
            pbg.audit_narrative_anti_bloat_and_offloading(["分子堆积分析：经 Holm 多重校正与 95% 置信区间核对。"])

    def test_concrete_action_anti_abstract_jargon_and_balanced_split(self) -> None:
        clean_blocks = [
            "单看单个分子的能级和平均扭角，C2、C4、C6 基本处在同一个水平。它们之间的性能差异主要来自成膜以后的分子堆积环境："
            "随着外侧支链加长，薄膜整体越来越松散；三个分子的发光母核虽然相同（并非分子极化度不同），但非极性碳链越长，周围可极化芳环密度越稀；"
            "此外，相邻芳环是面对面传递空穴，还是母核贴到隔壁给体一侧直接复合损耗，也会随之改变。"
        ]
        res_ok = pbg.audit_concrete_action_and_anti_abstract_jargon(
            clean_blocks, misleading_lookalikes=("分子极化度不同",)
        )
        self.assertTrue(res_ok["concrete_storyline_valid"])
        self.assertEqual(res_ok["storyline_blocks_checked"], 1)
        self.assertEqual(res_ok["lookalikes_checked"], 1)

        for bad_blk in (
            ["C2/C4/C6 的主要计算分化落在堆积拓扑、极化对比度与局部接触耦合上。"],
            ["我们把正反向转移之和定义为双向混杂启发指标，并统计无量纲核–翼损失权重。"],
            ["成膜后三者的极化对比度与踏脚石拓扑出现明显不同。"],
            ["三者之间，分化主要取决于成膜聚集尺寸、周围介质分布与芳环重叠方式（见表 6）。"],
            ["三者成膜后最主要的区别是分子极化度不同，导致陷阱深浅拉开差距。"],
        ):
            with self.assertRaises(ValueError):
                pbg.audit_concrete_action_and_anti_abstract_jargon(
                    bad_blk, misleading_lookalikes=("分子极化度不同",)
                )

        # Balanced retry splitter merges short ~300-char intro paragraph with following 1400-char sentences
        short_intro = "1. 凝聚相分子动力学：采用全原子力场经高温热退火驰豫后采集平衡轨迹。" + ("甲" * 260)
        long_body = ("第二段量子化学参数说明完整句子。" * 90) + "收尾句。"
        split_parts = hfr._split_chunk_for_retry(short_intro + "\n\n" + long_body)
        self.assertGreaterEqual(len(split_parts), 2)
        self.assertGreaterEqual(min(len(s) for s in split_parts), 600)

        # Domain context note and Gemini prompt omit codeword-obfuscation & Workspace .docx attachment triggers
        self.assertNotIn("C4", hfr.DEFAULT_DOMAIN_CONTEXT_NOTE)
        self.assertNotIn("代号", hfr.DEFAULT_DOMAIN_CONTEXT_NOTE)
        p_turn0 = hfr._format_gemini_part_prompt("demo_report.docx", "a" * 64, "b" * 64, "[]", "[]", "正文片段", "1/3")
        p_fup = hfr._format_gemini_followup_prompt("demo_report.docx", "a" * 64, "接续片段", "2/3")
        self.assertNotIn(".docx", p_turn0)
        self.assertNotIn(".docx", p_fup)
        with self.assertRaises(ValueError):
            pbg.audit_table_header_units([["样品", "带电质心距"]])
        self.assertTrue(pbg.audit_table_header_units([["样品", "带电质心距 (Å)"]])["table_header_units_valid"])

    def test_natural_human_prose_and_split_figures_with_standalone_methods(self) -> None:
        human_ok = [
            "这份固体薄膜只由同一种对称有机分子堆成，成对贴靠的母核比落单分子更能稳住电子。",
            "随着外侧支链从 8 碳加长到 16 碳，薄膜整体变得松散，两头给体面对面接触率随之下降。",
        ]
        hp_res = pbg.audit_natural_human_prose_and_anti_ai_tics(human_ok)
        self.assertTrue(hp_res["natural_human_prose_valid"])
        self.assertEqual(hp_res["blocks_checked"], 2)

        for ai_bad in (
            ["一句话结论：短支链分子效果最好。"],
            ["1. 薄膜里要同时顾住哪两件事：既要藏电子又要传空穴。"],
            ["单分子构象与轨道是否有差异，必须分两层看清而不能一刀切。"],
            ["三个支链分子在薄膜里的扭角全部收束在 48°。"],
            ["它们成膜后真正的区别出在三件事上：松紧、极化与贴靠。"],
            ["成膜表现分为：① 拆散大堆；② 降低周围极化背景。"],
            ["周围极化环境较弱（注意是周围极化密度被碳链稀释，并非分子极化度不同）。"],
            ["C2 | 8 碳支链 | 连接苯环扭开约 48° + 拆大堆留成对口袋 | 较优"],
        ):
            with self.assertRaises(ValueError):
                pbg.audit_natural_human_prose_and_anti_ai_tics(ai_bad)

        good_items = [
            {"kind": "p", "text": "图 2 给出了薄膜中环间扭转角的分布曲线。可以看到支链分子峰值右移到 48°，说明支链确实把连接苯环顶歪了。"},
            {"kind": "fig_cap", "text": "图 2. 室温薄膜中连接苯环扭转角分布。"},
            {"kind": "p", "text": "图 3 中蓝色柱对比了电子与空穴的空间重叠度，短支链分子降到 0.660，证明分子内电荷交叠明显减小。"},
            {"kind": "fig_cap", "text": "图 3. 单分子激发态重叠度与发光振子强度对比。"},
        ]
        good_methods = [
            "采用 GROMACS 2023.4 对 128 分子周期盒开展 300 K 分子动力学采样，并在 ωB97X-D3/def2-TZVP 水平核算激发态重叠度与四点重组能。"
        ]
        sf_ok = pbg.audit_split_figures_and_standalone_methods(good_items, good_methods, require_standalone_methods=True)
        self.assertTrue(sf_ok["split_figures_and_methods_valid"])
        self.assertEqual(sf_ok["figures_verified"], 2)
        self.assertTrue(sf_ok["standalone_methods_present"])

        # Reject missing standalone methods when required
        with self.assertRaises(ValueError):
            pbg.audit_split_figures_and_standalone_methods(good_items, [], require_standalone_methods=True)
        # Reject composite (a)(b)(c)(d) 4-panel figure dump
        with self.assertRaises(ValueError):
            pbg.audit_split_figures_and_standalone_methods(
                [
                    good_items[0],
                    {"kind": "fig_cap", "text": "图 2. 单分子结果汇总：（a）扭角分布；（b）刚性扫描；（c）振子强度；（d）自旋分布。"},
                ],
                good_methods,
            )
        # Reject back-to-back unseparated figure dump
        with self.assertRaises(ValueError):
            pbg.audit_split_figures_and_standalone_methods(
                [good_items[0], good_items[1], good_items[3]],
                good_methods,
            )
        # Reject lazy 'as shown in Fig 2' with zero visual/causal explanation
        with self.assertRaises(ValueError):
            pbg.audit_split_figures_and_standalone_methods(
                [
                    {"kind": "p", "text": "单分子扭转角的模拟统计结果如图 2 所示。"},
                    {"kind": "fig_cap", "text": "图 2. 扭转角结果。"},
                ],
                good_methods,
            )

    def test_prewriting_reconciliation_circuit_breaker_and_two_round_closeout(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "pde_core.py").write_text("rhs = d_term - k_ox * c_viii\n", encoding="utf-8")
            doc_blocks = [
                "连续流放大 20 mmol 制得砜产物 3l 共 5.7 g（91%），反应扩散层厚度约 0.90 μm，主异构体占 92.0%，方程含 -k_ox 过氧化汇项。"
            ]
            rec_ok = {
                "mass_yield_checks": [
                    {
                        "compound_id": "3l",
                        "molecular_weight_g_mol": TEST_MW_3L,
                        "scale_mmol": TEST_SCALE_20_MMOL,
                        "yield_fraction": TEST_YIELD_91,
                        "reported_mass_g": TEST_MASS_5_7_G,
                        "rel_tol": TEST_TOL_3_PCT,
                        "doc_anchor": "3l 共 5.7 g",
                    }
                ],
                "formula_evaluation_checks": [
                    {
                        "check_id": "mu_layer",
                        "formula_kind": "reaction_diffusion_mu_um",
                        "inputs": {"d_cm2_s": TEST_DIFF_CM2, "k_m_inv_s_inv": TEST_RATE_K_MS, "c_bulk_m": TEST_BULK_C_M},
                        "reported_value": TEST_MU_0_90_UM,
                        "rel_tol": TEST_TOL_3_PCT,
                        "unit_str": "μm",
                        "doc_anchor": "0.90 μm",
                    },
                    {
                        "check_id": "isomer_pct",
                        "formula_kind": "boltzmann_major_pct_298k",
                        "inputs": {"delta_g_kcal_mol": TEST_DG_1_45_KCAL},
                        "reported_value": TEST_BOLTZ_92_PCT,
                        "rel_tol": TEST_TOL_1_PCT,
                        "unit_str": "%",
                        "doc_anchor": "92.0%",
                    },
                ],
                "code_equation_term_checks": [
                    {
                        "equation_id": "eq_s5",
                        "source_script": "pde_core.py",
                        "required_code_tokens": ["- k_ox * c_viii"],
                        "required_doc_anchors": ["-k_ox"],
                    }
                ],
            }
            r_res = pbrc.audit_prewriting_reconciliation_ledger(rec_ok, doc_blocks, workspace_dir=ws)
            self.assertTrue(r_res["prewriting_reconciliation_valid"])
            self.assertEqual(r_res["total_checks"], TEST_CHECKS_FOUR)

            # Wrong compound MW (3n = 223.23 -> 4.06 g != 5.7 g) caught immediately at Step 0
            bad_mw = {**rec_ok, "mass_yield_checks": [{**rec_ok["mass_yield_checks"][0], "molecular_weight_g_mol": TEST_MW_WRONG_3N}]}
            with self.assertRaises(ValueError):
                pbrc.audit_prewriting_reconciliation_ledger(bad_mw, doc_blocks, workspace_dir=ws)

            # 28 nm unit slip (0.028 um vs 0.894 um) caught immediately at Step 0
            bad_mu = {
                **rec_ok,
                "formula_evaluation_checks": [
                    {**rec_ok["formula_evaluation_checks"][0], "reported_value": TEST_MU_WRONG_0_028_UM}
                ],
            }
            with self.assertRaises(ValueError):
                pbrc.audit_prewriting_reconciliation_ledger(bad_mu, doc_blocks, workspace_dir=ws)

            # Single-strike circuit breaker forbids retrying timed-out web channel in round 2
            cb_ok = pbrc.audit_external_channel_circuit_breaker(
                [
                    {
                        "channel_id": "node02_gemini_web",
                        "round_index": 1,
                        "status": "UPSTREAM_PRECOMMIT_300S_ABORT",
                        "disclosed_to_user": True,
                        "diagnostic_note": "node02 root /app precommit 300s abort recorded transparently.",
                    },
                    {"channel_id": "win_codex_cli", "round_index": 1, "status": "SUCCESS"},
                    {"channel_id": "win_codex_cli", "round_index": 2, "status": "SUCCESS"},
                ]
            )
            self.assertEqual(cb_ok["open_circuits"], ("node02_gemini_web",))
            with self.assertRaises(ValueError):
                pbrc.audit_external_channel_circuit_breaker(
                    [
                        {
                            "channel_id": "node02_gemini_web",
                            "round_index": 1,
                            "status": "UPSTREAM_PRECOMMIT_300S_ABORT",
                            "disclosed_to_user": True,
                            "diagnostic_note": "first timeout",
                        },
                        {
                            "channel_id": "node02_gemini_web",
                            "round_index": 2,
                            "status": "UPSTREAM_PRECOMMIT_300S_ABORT",
                            "disclosed_to_user": True,
                            "diagnostic_note": "wasted second timeout",
                        },
                    ]
                )

            # Bounded delta closeout caps full LLM rounds at <= 2 and blocks post-zero-blocker rounds
            base_paras = [
                "内容提要",
                "本报告围绕双石墨棒成对电催化环加成体系展开，室温收率达到 94%，单晶确证主产物构型，反应能垒显著降低且副产物仅为水分子。",
                "1. 阴阳两极协同催化主线",
                "图 1 柱状图对比了不同电极与溶剂收率，双石墨棒在乙腈中达到 94%，表明碳表面有利于自由基氢转移。",
                "图 1. 单变量反应条件收率柱状对比。",
                "2. 计算方法与指标定义说明",
                "采用隐式乙腈溶剂化连续介质模型结合杂化泛函与三劈裂价基组优化各驻点与过渡态几何构型，并计算准谐振吉布斯自由能修正。",
                "3. 模型适用范围与后续验证边界",
                "1. 当前稳态一维反应扩散方程尚未直接模拟微通道反应器内的三维对流混合分布。",
                "2. 后续仍需结合原位红外光谱直接捕捉近电极短寿命自由基中间体信号。",
                "附录：控制方程补充",
                "以下列出稳态质量守恒式。",
            ]
            final_paras = list(base_paras)
            final_paras[3] = "图 1 柱状图对比了不同电极与溶剂收率，双石墨棒在乙腈中达到 94%，与碳表面促进自由基氢转移的图像相容。"

            conv_ok = {
                "rounds": [
                    {"round_index": 1, "blocker_count": 2, "style_or_gloss_count": 3, "spawned_full_llm_panel": True},
                    {"round_index": 2, "blocker_count": 0, "style_or_gloss_count": 1, "spawned_full_llm_panel": True},
                ],
                "unresolved_blockers_remaining": 0,
                "channel_events": [{"channel_id": "win_codex_cli", "round_index": 1, "status": "SUCCESS"}],
            }
            dc = pbrc.verify_bounded_delta_closeout(base_paras, final_paras, conv_ok)
            self.assertTrue(dc["delta_closeout_valid"])
            self.assertEqual(dc["changed_block_count"], 1)

            # Reject > 2 rounds
            with self.assertRaises(ValueError):
                pbrc.verify_bounded_delta_closeout(
                    base_paras,
                    final_paras,
                    {**conv_ok, "rounds": conv_ok["rounds"] + [{"round_index": TEST_ROUNDS_THREE, "blocker_count": 0, "style_or_gloss_count": 1, "spawned_full_llm_panel": True}]},
                )
            # Reject round 2 after round 1 already had 0 blockers
            with self.assertRaises(ValueError):
                pbrc.verify_bounded_delta_closeout(
                    base_paras,
                    final_paras,
                    {
                        **conv_ok,
                        "rounds": [
                            {"round_index": 1, "blocker_count": 0, "style_or_gloss_count": 2, "spawned_full_llm_panel": True},
                            {"round_index": 2, "blocker_count": 0, "style_or_gloss_count": 1, "spawned_full_llm_panel": True},
                        ],
                    },
                )
            # Reject sneaking an unaudited new number (99%) during local closeout
            sneaky_paras = list(final_paras)
            sneaky_paras[3] = sneaky_paras[3].replace("94%", "99%")
            with self.assertRaises(ValueError):
                pbrc.verify_bounded_delta_closeout(base_paras, sneaky_paras, conv_ok)


if __name__ == "__main__":
    unittest.main()
