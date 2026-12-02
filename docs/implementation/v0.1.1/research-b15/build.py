"""Build B15: five-paper HSK1-3 research evidence screening; no schema changes."""
import collections, hashlib, json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[4]
D = pathlib.Path(__file__).resolve().parent
B14 = ROOT / "knowledge/v0.1.1/chinese-integrated-b14"
E13 = ROOT / "knowledge/v0.1.1/hsk-task-topic-b13-evidence"
E14 = ROOT / "knowledge/v0.1.1/hsk-legacy-exam-b14-evidence"
OUT = ROOT / "knowledge/v0.1.1/chinese-integrated-b15"
EOUT = ROOT / "knowledge/v0.1.1/hsk-research-b15-evidence"

V = "0.1.1-hsk-integrated-b15"
EV = "0.1.1-hsk-research-b15"
BV = "0.1.1-hsk-integrated-b14"
BEV13 = "0.1.1-hsk-task-topic-b13"
BEV14 = "0.1.1-hsk-legacy-exam-b14"

B14_SHA = "cbebec5b70bc62c9cf9d3ee5876191c12829087d05ca8ffe98c1194c115228e3"
E13_SHA = "a5cb8eb6fa60cc6cf5d33a184cf5d5e500f3e8c507bd97aade880c55c45e8254"
E14_SHA = "677bd76b8744713affbdae56c7b4707d6be760b45336c8f39d69866c37bc8a39"

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def need(ok, message):
    if not ok:
        raise ValueError(message)

def ref(kind, owner, stable_id):
    return dict(package_id="chinese", version=V, kind=kind, owner=owner, stable_id=stable_id)

def eref(kind, stable_id):
    return dict(package_id="evidence", version=EV, kind=kind, owner="EVIDENCE", stable_id=stable_id)

def prov(path, pointer, status):
    p = ROOT / path
    need(p.is_file(), "missing provenance source " + path)
    return dict(source_path=path, source_sha256=sha(p), json_pointer=pointer, source_status=status)

def refs(x):
    if isinstance(x, dict):
        if set(x) == {"package_id", "version", "kind", "owner", "stable_id"}:
            yield x
        else:
            for value in x.values():
                yield from refs(value)
    elif isinstance(x, list):
        for value in x:
            yield from refs(value)

def rewrite(x):
    if isinstance(x, list):
        return [rewrite(v) for v in x]
    if isinstance(x, dict):
        if set(x) == {"package_id", "version", "kind", "owner", "stable_id"}:
            if x["package_id"] == "chinese":
                need(x["version"] == BV, "unexpected B14 Chinese ref " + x["stable_id"])
                return {**x, "version": V}
            return x
        return {k: rewrite(v) for k, v in x.items()}
    return x

def jsonl_rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

def source_record(doc, index):
    sid = doc["source_id"]
    return dict(
        kind="Source",
        stable_id=sid,
        owner="EVIDENCE",
        status="HOLD",
        conditions=[
            "Owner Drive PDF was actually downloaded; actual byte SHA256 matches the S01 Drive provider metadata.",
            "Every PDF page was extracted with pypdf 5.9.0 and per-page text SHA256 was recorded; raw page text is not stored.",
            "The paper was read and screened for sample, method, findings, limitations and HSK1-3 applicability.",
            "Bibliographic authority and rights are recorded separately from byte identity; only P5 has an official journal-site identity match."
        ],
        negative_boundary=(
            "Byte/page hashes establish file identity and reproducible extraction only. They do not establish copyright permission, "
            "official HSK membership, universal learner effects, professional Oracle acceptance or permission to redistribute the paper. "
            "No full text, examples, tables or raw PDF is included."
        ),
        provenance=[
            prov("docs/implementation/v0.1.1/research-b15/source-evidence.json",
                 f"/documents/{index}", "OWNER_DRIVE_BYTES_HASH_VERIFIED_AND_CONTENT_SCREENED"),
            prov("docs/implementation/v0.1.1/research-b15/source-verification-results.json",
                 f"/details/{index}", "LOCAL_BYTES_AND_PAGE_TEXT_HASH_VERIFICATION")
        ],
        title=doc["title"],
        identifier="sha256:" + doc["pdf_sha256"],
        access="OWNER_DRIVE_ACTUAL_BYTES_AND_ALL_PAGE_TEXT_HASHES_VERIFIED",
        rights="HOLD",
        qualification="HOLD",
        bibliography=(
            f"Authors={'; '.join(doc['authors'])}; journal={doc['journal']}; year={doc['year']}; "
            f"issue={doc['issue']}; printed_pages={doc['printed_pages']}; PDF_pages={doc['pdf_page_count']}; "
            f"publication_identity={doc['public_metadata_status']}; public_refs={'; '.join(doc['public_refs']) or 'NONE_FOUND'}."
        ),
        recorded_locator="OWNER_DRIVE_PRIVATE_FILE; exact Drive file ID/path intentionally withheld from repository.",
        recorded_rights="NO_PUBLIC_REPRODUCTION_OR_DERIVATIVE_REDISTRIBUTION_RIGHTS_INFERRED"
    )

def locator_record(doc, index):
    attribution = "VERIFIED" if doc["paper_key"] == "P5" else "RECORDED_NOT_REVERIFIED"
    pages = ", ".join(str(p) for p in doc["pdf_relevant_pages"])
    return dict(
        kind="Locator",
        stable_id=doc["locator_id"],
        owner="H04",
        status="HOLD",
        conditions=[
            "Locator uses the exact PDF page indices of the owner-Drive source; all pages have a pinned text hash.",
            "Relevant pages were actually read; only a short original summary is retained.",
            "P5 title/author/issue were cross-checked against the official journal site; other publication identities remain self-described or secondary-index matched."
        ],
        negative_boundary=(
            "A page locator and matching file hash do not prove publisher authority, peer-review status, copyright rights, "
            "official HSK membership or learner-outcome validity."
        ),
        provenance=[
            prov("docs/implementation/v0.1.1/research-b15/source-evidence.json",
                 f"/documents/{index}/pdf_relevant_pages", "OWNER_DRIVE_SOURCE_PAGE_LOCATOR"),
            prov("docs/implementation/v0.1.1/research-b15/source-verification-results.json",
                 f"/details/{index}/page_text_sha256", "LOCAL_PAGE_TEXT_HASH_VERIFICATION")
        ],
        source_ref=eref("Source", doc["source_id"]),
        location=f"Owner Drive PDF; PDF page(s) {pages}; PDF page indices are used where printed pagination is not independently verified; no full text copied.",
        attribution=attribution,
        verification=(
            f"Actual downloaded bytes SHA256 {doc['pdf_sha256']} matches S01 provider metadata; "
            f"{doc['pdf_page_count']} page-text hashes recorded with pypdf 5.9.0. "
            f"Publication identity={doc['public_metadata_status']}; rights and professional qualification remain HOLD."
        )
    )

def main():
    b14m = B14 / "chinese.manifest.json"
    e13m = E13 / "evidence.manifest.json"
    e14m = E14 / "evidence.manifest.json"
    need(sha(b14m) == B14_SHA, "B14 manifest pin")
    need(sha(e13m) == E13_SHA, "B13 evidence manifest pin")
    need(sha(e14m) == E14_SHA, "B14 evidence manifest pin")

    b14m_obj = json.loads(b14m.read_text(encoding="utf-8"))
    b14rows = []
    for f in b14m_obj["files"]:
        if f["format"] != "JSONL_RECORDS":
            continue
        p = B14 / f["path"]
        need(sha(p) == f["sha256"], "B14 shard hash " + f["path"])
        rr = jsonl_rows(p)
        need(len(rr) == f["record_count"], "B14 shard count " + f["path"])
        b14rows.extend(rr)
    need(len(b14rows) == 6907, "B14 base record count")
    b14idx = {(r["kind"], r["stable_id"]): r for r in b14rows}
    need(len(b14idx) == len(b14rows), "B14 duplicate IDs")

    source_path = "docs/implementation/v0.1.1/research-b15/source-evidence.json"
    verify_path = "docs/implementation/v0.1.1/research-b15/source-verification-results.json"
    screen_path = "docs/implementation/v0.1.1/research-b15/paper-screening.json"
    source_file = D / "source-evidence.json"
    verify_file = D / "source-verification-results.json"
    screen_file = D / "paper-screening.json"
    need(source_file.is_file() and verify_file.is_file() and screen_file.is_file(), "B15 source files missing")
    evidence = json.loads(source_file.read_text(encoding="utf-8"))
    verification = json.loads(verify_file.read_text(encoding="utf-8"))
    screening = json.loads(screen_file.read_text(encoding="utf-8"))
    need(evidence["schema"] == "learn-kg-b15-research-evidence-v1", "B15 evidence schema")
    need(evidence["rights"] == "HOLD" and evidence["official_hsk_membership"] == "UNKNOWN_HOLD", "B15 evidence scope")
    need(verification["status"] == "SOURCE_BYTES_AND_PAGE_TEXT_HASHES_VERIFIED_LOCALLY", "B15 verification status")
    need(verification["verified_documents"] == 5 and verification["verified_pdf_pages"] == 79, "B15 verification denominator")
    need(verification["provider_sha256_matches_actual_download_sha256"] is True, "B15 provider byte hashes")
    need(verification["repeat_extraction_identical"] is True, "B15 repeated page extraction")
    need(len(evidence["documents"]) == 5 and len(screening["documents"]) == 5, "B15 five-paper denominator")
    need(all("file_id" not in json.dumps(x, ensure_ascii=False) and "drive_path" not in json.dumps(x, ensure_ascii=False) for x in evidence["documents"]), "private Drive locator leaked")

    evidence_rows = []
    locator_rows = []
    doc_by_key = {}
    for i, doc in enumerate(evidence["documents"]):
        need(doc["pdf_sha256"] == doc["provider_sha256"], "source provider hash mismatch " + doc["paper_key"])
        need(len(verification["details"][i]["page_text_sha256"]) == doc["pdf_page_count"], "page hash count " + doc["paper_key"])
        doc_by_key[doc["paper_key"]] = doc
        evidence_rows.append(source_record(doc, i))
        locator_rows.append(locator_record(doc, i))

    topic_id = "H04.B15.TOPIC.RESEARCH_EVIDENCE"
    req_id = "H04.B15.REQ.FIVE_PAPER_SCREENING"
    source_status = "OWNER_DRIVE_BYTES_AND_PAGE_TEXT_HASH_VERIFIED; PUBLICATION_AUTHORITY_AND_RIGHTS_REMAIN_SEPARATE"
    topic = dict(
        kind="Topic",
        stable_id=topic_id,
        owner="H04",
        status="CANDIDATE",
        conditions=[
            "仅组织B15五篇预选研究论文中实际阅读并筛选的有限研究证据。",
            "研究发现按直接相关、可迁移方法、仅供后续一般学习知识使用进行分层。",
            "论文内容不转化为当前HSK官方词汇/语法成员或固定学习顺序。"
        ],
        negative_boundary="这是项目研究证据分类，不是HSK官方话题、标准层级、能力目标或课程要求。",
        provenance=[prov(source_path, "/scope", "PROJECT_AUTHORED_BOUNDED_RESEARCH_SCOPE")],
        label="HSK1–3定向研究证据（非标准成员）",
        depth=1,
        parent_ref=None
    )
    requirement = dict(
        kind="Requirement",
        stable_id=req_id,
        owner="H04",
        status="CANDIDATE",
        conditions=[
            "实际阅读五篇预选PDF，记录样本/对象、方法、主要发现、限制和当前范围适用性。",
            "对可追溯、有限且可反驳的发现建立候选Claim；对不可直接用于HSK1–3的内容保留不采纳理由。",
            "继承S01文件字节索引；不全量扫描570篇研究PDF。"
        ],
        negative_boundary="五篇预选文献不是系统综述或完整研究分母；不证明来源同行评审、出版方背书、版权许可、官方HSK成员资格或学习者实际成效。",
        provenance=[prov(screen_path, "/documents", "FIVE_SELECTED_PAPERS_ACTUALLY_SCREENED")],
        topic_ref=ref("Topic", "H04", topic_id),
        scope="HSK1–3五篇定向研究论文的来源身份、研究内容与有限适用性筛选",
        source_leads=[doc["pdf_sha256"] for doc in evidence["documents"]],
        coverage_status="FIVE_PRESELECTED_PAPERS_SCREENED_NOT_SYSTEMATIC_REVIEW"
    )

    loc_by_key = {k: ref("Locator", "H04", doc["locator_id"]) for k, doc in doc_by_key.items()}
    claims = []
    claim_specs = [
        ("P1", "H04.B15.CLAIM.P1.JAPANESE_BEGINNER_CHUNK_OUTPUT",
         "BOUNDED_EMPIRICAL_ASSOCIATION",
         "在该研究所选的日本母语初级汉语学习者口语语料中，作者报告固定语块和框架语块的输出数量与口语输出水平呈负向关联，并分析了相似误用、语素遗漏和成分赘余等偏误。",
         [
             "研究对象是日本母语初级汉语学习者，结论只在该研究样本、语料和语块操作定义下成立。",
             "论文报告的是关联/预测分析，不是证明语块数量导致口语水平下降的因果实验。",
             "搭配语块输出较少，不能将其输出情况与固定语块/框架语块混为一谈。"
         ],
         "不得解释为增加语块会降低口语水平；不得外推到其他母语群体、所有HSK1–3学习者或缅语母语学习者；不形成官方HSK成员或学习顺序。"),
        ("P2", "H04.B15.CLAIM.P2.FUNCTION_WORD_KB_DESIGN",
         "KNOWLEDGE_BASE_DESIGN_PROPOSAL",
         "该研究提出面向国际中文教育的现代汉语虚词知识库方案，区分原始资源库、初始知识库和核心知识库，并建议在核心知识中组织语法信息、学习者偏误和易混虚词等内容；词项信息可包括读音、词性、等级、释义、用法、例句和近义辨析。",
         [
             "这是知识库设计与建设流程方案，不是对学习成效或知识图谱推理正确性的独立实证验证。",
             "其字段建议用于检查现有知识表达是否充分；本项目优先复用现有H02/H03/Claim/Case/Relation结构。"
         ],
         "不据此新增schema、导入器、独立知识库运行时或自动生成官方HSK成员；不将论文中的词表/等级标签自动采纳为当前HSK标准。"),
        ("P3", "H04.B15.CLAIM.P3.LE_ERROR_CATEGORIES",
         "RESEARCH_REVIEW_ERROR_TAXONOMY",
         "该综述归纳的汉语助词“了”二语习得偏误类别包括误加、遗漏、错序和误代；作者指出相关偏误研究中有83篇涉及“了1”和“了2”的习得及偏误。",
         [
             "这是对既有研究的综述归纳，不是该论文新采集的学习者样本。",
             "83篇是文中所述偏误/习得研究文献数量，不代表HSK1–3学习者总体、错误发生频率或四类偏误的排名。"
         ],
         "不把四类偏误解释为当前HSK1–3的实测分布，不推断不同母语学习者的偏误概率，不存储原论文例句或题目。"),
        ("P3", "H04.B15.CLAIM.P3.LE_ACQUISITION_ORDER_UNRESOLVED",
         "RESEARCH_REVIEW_CONFLICTING_FINDINGS",
         "该综述指出，关于“了1”与“了2”的习得先后，既有研究得出相反结论；句式分类、习得标准和语料来源差异降低了研究间的可比性，因此该问题至今没有定论。",
         [
             "该结论是对不同研究结果及方法差异的综述判断。",
             "论文明确指出，现有证据不足以确定统一的“了1/了2”习得顺序。"
         ],
         "不得将“了1先于了2”或“了2先于了1”固化为统一课程顺序、HSK等级成员或学习者掌握阈值。"),
        ("P4", "H04.B15.CLAIM.P4.GRAMMAR_EXPLANATION_PATTERN",
         "TEXTBOOK_CONTENT_ANALYSIS_METHOD",
         "对2010年后出版的14套辅助性语法教材的分析，将语法点讲解模式归纳为三类九种，并将“说明+展示+练习”概括为基本模式；其中6套教材适用于初级阶段学习者。",
         [
             "研究对象是选定的14套教材，不是对学习者教学成效的对照实验。",
             "该结果可作为语法知识条目可读性和教学呈现的参考，不构成官方HSK等级或语法点成员资格。"
         ],
         "不声称该模式对所有语法点或学习者均最有效；不将教材分级结果映射为当前HSK1–3官方成员。")
    ]
    screen_index = {d["paper_key"]: i for i, d in enumerate(screening["documents"])}
    for paper_key, stable_id, claim_type, statement, conditions, negative in claim_specs:
        idx = screen_index[paper_key]
        claims.append(dict(
            kind="Claim",
            stable_id=stable_id,
            owner="H04",
            status="CANDIDATE",
            conditions=conditions,
            negative_boundary=negative,
            provenance=[
                prov(source_path, f"/documents/{idx}", source_status),
                prov(screen_path, f"/documents/{idx}", "ACTUAL_CONTENT_SCREENING_WITH_LIMITATIONS")
            ],
            topic_id=topic_id,
            requirement_id=req_id,
            claim_type=claim_type,
            statement=statement,
            source_status=source_status,
            locator_refs=[loc_by_key[paper_key]],
            case_refs=[],
            validation_refs=[],
            supersedes_refs=[],
            refinement_of=None
        ))

    # P5 is deliberately evidence-only in B15: transferable general learning method, deferred to v0.1.3.
    new_h04 = [topic, requirement, *locator_rows, *claims]
    need(len(new_h04) == 12, "B15 expected 12 H04 additions")
    out = [rewrite(r) for r in b14rows] + new_h04
    # Evidence-to-content binding: the two bounded 了 review claims are relevant
    # to the three existing 了 constructions. Reuse Construction.claim_refs;
    # do not add a new Relation type or change the schema.
    le_claims = [
        "H04.B15.CLAIM.P3.LE_ERROR_CATEGORIES",
        "H04.B15.CLAIM.P3.LE_ACQUISITION_ORDER_UNRESOLVED"
    ]
    linked_constructions = ["H04.B02.G14", "H04.B02.G19", "H04.CORE.G15"]
    for record in out:
        if record["kind"] == "Construction" and record["stable_id"] in linked_constructions:
            for claim_id in le_claims:
                record["claim_refs"].append(ref("Claim", "H04", claim_id))
    idx = {(r["kind"], r["stable_id"]): r for r in out}
    need(len(idx) == len(out), "B15 duplicate Chinese IDs")
    ev_idx = {(r["kind"], r["stable_id"]): r for r in evidence_rows}
    need(len(ev_idx) == len(evidence_rows), "B15 duplicate evidence IDs")

    # Load the two inherited evidence packages for exact reference resolution.
    inherited = {}
    for ep, expected, version in [(E13, E13_SHA, BEV13), (E14, E14_SHA, BEV14)]:
        mp = ep / "evidence.manifest.json"
        need(sha(mp) == expected, "inherited evidence manifest pin " + version)
        m = json.loads(mp.read_text(encoding="utf-8"))
        rows = []
        for f in m["files"]:
            if f["format"] == "JSONL_RECORDS":
                p = ep / f["path"]
                need(sha(p) == f["sha256"], "inherited evidence shard hash " + version)
                rows.extend(jsonl_rows(p))
        inherited[version] = {(r["kind"], r["stable_id"]): r for r in rows}

    for record in out:
        if record["kind"] == "Claim":
            topic = idx.get(("Topic", record["topic_id"]))
            requirement_target = idx.get(("Requirement", record["requirement_id"]))
            need(topic is not None and topic["owner"] == record["owner"], "B15 claim topic " + record["stable_id"])
            need(requirement_target is not None and requirement_target["owner"] == record["owner"], "B15 claim requirement " + record["stable_id"])
            need(requirement_target["topic_ref"]["stable_id"] == topic["stable_id"], "B15 requirement topic link " + record["stable_id"])
        for q in refs(record):
            if q["package_id"] == "chinese":
                need(q["version"] == V and (q["kind"], q["stable_id"]) in idx, "dangling B15 Chinese ref " + q["stable_id"])
                target = idx[(q["kind"], q["stable_id"])]
            else:
                need(q["package_id"] == "evidence", "unknown B15 package ref " + q["stable_id"])
                if q["version"] == EV:
                    need((q["kind"], q["stable_id"]) in ev_idx, "dangling B15 evidence ref " + q["stable_id"])
                    target = ev_idx[(q["kind"], q["stable_id"])]
                else:
                    need(q["version"] in inherited and (q["kind"], q["stable_id"]) in inherited[q["version"]],
                         "dangling inherited evidence ref " + q["stable_id"])
                    target = inherited[q["version"]][(q["kind"], q["stable_id"])]
            need(target["owner"] == q["owner"], "B15 ref owner mismatch " + q["stable_id"])

    OUT.mkdir(parents=True, exist_ok=True)
    EOUT.mkdir(parents=True, exist_ok=True)
    by_owner = {k: [] for k in ("H02", "H03", "H04")}
    for record in out:
        by_owner[record["owner"]].append(record)
    files = []
    for owner in ("H02", "H03", "H04"):
        p = OUT / (owner + ".jsonl")
        p.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n" for r in by_owner[owner]), encoding="utf-8")
        files.append(dict(path=p.name, format="JSONL_RECORDS", record_count=len(by_owner[owner]), sha256=sha(p)))

    readme = """# Chinese HSK integrated candidate B15

B15 is an exact successor to B14. It preserves all B14 records semantically and rebinds only the Chinese package version in typed references. It adds five research Source records in the separate evidence package and five H04 Locators, one bounded research-evidence Topic, one screening Requirement and five candidate research Claims. The two 了 research Claims are bound through the existing Construction.claim_refs field to three existing 了 constructions (six typed links); no new relation type or schema change is introduced.

The five papers were actually downloaded and read. All five actual PDF byte hashes match the S01 Drive provider hashes; all 79 PDF pages have reproducible pypdf 5.9.0 text hashes. Exact Drive IDs/paths remain owner-local and are not published.

P1 is bounded to Japanese L1 beginner learners; P2 and P4 are transferable knowledge/grammar presentation methods; P3 records the four reported error categories and the unresolved 了1/了2 acquisition-order evidence; P5 is kept outside the HSK package and deferred to the general learning knowledge stream in v0.1.3.

No official HSK membership, peer-review status beyond explicitly verified public metadata, copyright permission, learner outcome, TaskSpec, Goal, score threshold, new schema, importer change, raw PDF or full paper text is asserted. All new research Claims remain CANDIDATE; Source/Locator qualification and rights remain HOLD.
"""
    rp = OUT / "README.md"
    rp.write_text(readme, encoding="utf-8")
    files.append(dict(path="README.md", format="MARKDOWN", record_count=0, sha256=sha(rp)))

    evp = EOUT / "records.jsonl"
    evp.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
                            for r in sorted(evidence_rows, key=lambda r: (r["kind"], r["stable_id"]))), encoding="utf-8")
    em = dict(
        package_id="evidence",
        version=EV,
        schema_version="learn-kg-canonical-candidate-1",
        status="CANDIDATE",
        rights="HOLD",
        owners=["EVIDENCE"],
        dependencies=[],
        qualification_receipt_refs=[],
        files=[dict(path="records.jsonl", format="JSONL_RECORDS", record_count=len(evidence_rows), sha256=sha(evp))]
    )
    emp = EOUT / "evidence.manifest.json"
    emp.write_text(json.dumps(em, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    emsha = sha(emp)

    manifest = dict(
        package_id="chinese",
        version=V,
        schema_version="learn-kg-canonical-candidate-1",
        status="CANDIDATE",
        rights="HOLD",
        owners=["H02", "H03", "H04"],
        dependencies=[
            dict(package_id="evidence", version=BEV13, manifest_sha256=sha(e13m)),
            dict(package_id="evidence", version=BEV14, manifest_sha256=sha(e14m)),
            dict(package_id="evidence", version=EV, manifest_sha256=emsha)
        ],
        qualification_receipt_refs=[],
        files=files
    )
    mp = OUT / "chinese.manifest.json"
    mp.write_text(json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")

    counts = collections.Counter(r["kind"] for r in out)
    result = dict(
        status="B15_BUILT_FIVE_PAPER_RESEARCH_CANDIDATE",
        base_version=BV,
        base_manifest_sha256=B14_SHA,
        base_records=len(b14rows),
        version=V,
        manifest_sha256=sha(mp),
        output_records=len(out),
        added_records=len(out) - len(b14rows),
        typed_refs=sum(1 for r in out for _ in refs(r)),
        counts=dict(counts),
        evidence_version=EV,
        evidence_manifest_sha256=emsha,
        evidence_records=len(evidence_rows),
        evidence_counts=dict(collections.Counter(r["kind"] for r in evidence_rows)),
        verified_papers=verification["verified_documents"],
        verified_pdf_pages=verification["verified_pdf_pages"],
        verified_page_text_hashes=verification["verified_page_text_hashes"],
        provider_hashes_match=verification["provider_sha256_matches_actual_download_sha256"],
        repeated_extraction_identical=verification["repeat_extraction_identical"],
        p5_claims_in_hsk_package=0,
        le_research_claims_linked_to_constructions=6,
        linked_constructions=["H04.B02.G14", "H04.B02.G19", "H04.CORE.G15"],
        raw_pdf_or_fulltext_included=False,
        task_specs_created=0,
        goals_created=0,
        schema_changed=False,
        importer_changed=False,
        rights="HOLD",
        official_hsk_membership="UNKNOWN_HOLD",
        professional_acceptance="NOT_PERFORMED"
    )
    (D / "build-results.json").write_text(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()