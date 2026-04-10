# 1. Bao Cao Lab 7: Embedding & Vector Store

**Ho ten:** Nguyen Ngoc Tan
**MSSV:** 2A202600190
**Ngay:** 2026-04-10

---

## 1.1. Warm-up (5 diem)

### 1.1.1. Cosine Similarity (Ex 1.1)

**High cosine similarity nghia la gi?**
> Hai text chunks co high cosine similarity khi vector embedding cua chung gan cung huong trong khong gian nhieu chieu, nghia la noi dung ngu nghia cua chung giong nhau hoac lien quan manh.

**Vi du HIGH similarity:**
- Sentence A: "The car is very fast"
- Sentence B: "This vehicle moves at high speed"
- Tai sao tuong dong: Ca hai deu noi ve phuong tien di chuyen nhanh, chi khac tu vung nhung cung ngu nghia.

**Vi du LOW similarity:**
- Sentence A: "Machine learning is a subset of AI"
- Sentence B: "The weather today is beautiful"
- Tai sao khac: Hai cau thuoc hai linh vuc hoan toan khac nhau (cong nghe vs thoi tiet), khong co lien quan ngu nghia.

**Tai sao cosine similarity duoc uu tien hon Euclidean distance cho text embeddings?**
> Cosine similarity do goc giua 2 vector, khong quan tam do dai (magnitude). Dieu nay quan trong vi hai van ban cung noi dung nhung dai ngan khac nhau se co vector cung huong nhung khac do dai — cosine van nhan ra chung giong nhau, trong khi Euclidean distance se cho rang chung khac nhau.

### 1.1.2. Chunking Math (Ex 1.2)

**Document 10,000 ky tu, chunk_size=500, overlap=50. Bao nhieu chunks?**
> Cong thuc: `num_chunks = ceil((doc_length - overlap) / (chunk_size - overlap))`
> = ceil((10000 - 50) / (500 - 50))
> = ceil(9950 / 450)
> = ceil(22.11)
> **Dap an: 23 chunks**

**Neu overlap tang len 100, chunk count thay doi the nao? Tai sao muon overlap nhieu hon?**
> num_chunks = ceil((10000 - 100) / (500 - 100)) = ceil(9900 / 400) = ceil(24.75) = **25 chunks**.
> Overlap lon hon nghia la step nho hon, nhay ngan hon, tao nhieu chunk hon. Overlap giup dam bao thong tin o ranh gioi giua 2 chunk khong bi mat — cau hoac y dang bi cat ngang se duoc lap lai o chunk tiep theo.

---

## 1.2. Document Selection — Nhom (10 diem)

### 1.2.1. Domain & Ly Do Chon

**Domain:** Chinh sach ban hang & dich vu xe dien VinFast tai Viet Nam

**Tai sao nhom chon domain nay?**
> Domain chinh sach VinFast co cau truc phu hop de test retrieval: chua bang gia (tabular data), dieu kien ap dung (prose), va ngay hieu luc (metadata). Du lieu thuc te, bang tieng Viet, voi nhieu van ban cap nhat theo thang — phù hop de danh gia cac chien luoc chunking khac nhau.

### 1.2.2. Data Inventory

| #   | Ten tai lieu                | Nguon                   | So ky tu | Metadata da gan               |
| --- | --------------------------- | ----------------------- | -------- | ----------------------------- |
| 1   | battery_0326.md             | VinFast internal policy | 2,835    | category=battery, source_doc  |
| 2   | charging_ev_0326.md         | VinFast internal policy | 1,304    | category=charging, source_doc |
| 3   | sales_0326.md               | VinFast internal policy | 1,058    | category=sales, source_doc    |
| 4   | discontinued_models_0326.md | VinFast internal policy | 2,655    | category=other, source_doc    |
| 5   | gas_to_ev_0326.md           | VinFast internal policy | 1,919    | category=other, source_doc    |
| 6   | sales_0426.md               | VinFast internal policy | 3,147    | category=sales, source_doc    |

### 1.2.3. Metadata Schema

| Truong metadata | Kieu   | Vi du gia tri                           | Tai sao huu ich cho retrieval?                                         |
| --------------- | ------ | --------------------------------------- | ---------------------------------------------------------------------- |
| category        | string | "battery", "charging", "sales", "other" | Loc truy van theo chu de, vd chi tim trong tai lieu pin khi hoi ve pin |
| source_doc      | string | "battery_0326.md"                       | Truy vet nguon goc chunk, biet chunk den tu file nao                   |
| chunk_num       | int    | 0, 1, 2, ...                            | Biet vi tri tuong doi cua chunk trong tai lieu goc                     |

---

## 1.3. Chunking Strategy — Ca nhan chon, nhom so sanh (15 diem)

### 1.3.1. Baseline Analysis

Chay `ChunkingStrategyComparator().compare()` tren 3 tai lieu:

| Tai lieu            | Strategy         | Chunk Count | Avg Length | Preserves Context?         |
| ------------------- | ---------------- | ----------- | ---------- | -------------------------- |
| battery_0326.md     | FixedSizeChunker | 7           | 448        | Khong — cat ngang bang gia |
| battery_0326.md     | SentenceChunker  | 5           | 564        | Mot phan — khong hieu bang |
| battery_0326.md     | RecursiveChunker | 7           | 403        | Mot phan — split theo \n\n |
| sales_0326.md       | FixedSizeChunker | 3           | 386        | Khong                      |
| sales_0326.md       | SentenceChunker  | 2           | 528        | Mot phan                   |
| sales_0326.md       | RecursiveChunker | 3           | 351        | Mot phan                   |
| charging_ev_0326.md | FixedSizeChunker | 3           | 468        | Khong                      |
| charging_ev_0326.md | SentenceChunker  | 2           | 650        | Mot phan                   |
| charging_ev_0326.md | RecursiveChunker | 3           | 433        | Mot phan                   |

### 1.3.2. Strategy Cua Toi

**Loai:** ContextAwareSectionChunker (custom strategy)

**Mo ta cach hoat dong:**
> ContextAwareSectionChunker split tai lieu theo markdown headers (##, ###). Moi chunk duoc prepend document title (# header) va parent section header de chunk tu chua ngu canh day du. Khi mot section qua lon (vuot chunk_size), no split theo ranh gioi dong (\n), khong bao gio cat giua mot row cua bang. Cac section nho lien ke duoc merge lai de tranh chunk qua nho.

**Tai sao toi chon strategy nay cho domain nhom?**
> Tai lieu VinFast co nhieu bang gia (tabular data) voi thong tin quan trong nhu gia pin, ngay ap dung, dieu kien. FixedSize cat ngang bang — mat header bang, mat ngu canh section. ContextAware giu nguyen bang va luon kem theo tieu de tai lieu + section, giup retrieval chinh xac hon khi query hoi ve mot dong xe cu the.

**Code snippet:**
```python
class ContextAwareSectionChunker:
    def __init__(self, chunk_size: int = 800, overlap_header: bool = True) -> None:
        self.chunk_size = chunk_size
        self.overlap_header = overlap_header

    def chunk(self, text: str) -> list[str]:
        # 1. Extract document title (# header)
        # 2. Parse sections by ## and ### headers
        # 3. Build chunks: merge small sections, split large ones
        # 4. Each chunk gets: doc_title + section_header + body
        ...

    def _split_large_section(self, header_prefix, body):
        # Split at line boundaries, never mid-row
        # budget = chunk_size - len(header_prefix)
        ...
```

### 1.3.3. So Sanh: Strategy cua toi vs Baseline (tren 6 tai lieu)

| Strategy              | Chunk Count | Avg Length | Min     | Max     | Std Dev   | Uniformity |
| --------------------- | ----------- | ---------- | ------- | ------- | --------- | ---------- |
| FixedSize(500)        | 31          | 457        | 119     | 500     | 109.4     | Excellent  |
| Recursive(500)        | 34          | 378        | 26      | 492     | 120.1     | Excellent  |
| Section               | 20          | 644        | 105     | 2,411   | 660.8     | Uneven     |
| Hybrid(500)           | 53          | 257        | 6       | 498     | 173.5     | Good       |
| **ContextAware(800)** | **28**      | **574**    | **166** | **800** | **189.8** | **Good**   |

**Nhan xet:**
- FixedSize co std thap nhat (109.4) nhung cat ngang bang, mat ngu canh
- Section co std cao nhat (660.8) vi co section qua lon (max 2,411)
- ContextAware can bang tot: khong co chunk qua nho (min=166), khong qua lon (max=800), va moi chunk deu co header context

### 1.3.4. So Sanh Voi Thanh Vien Khac

| Thanh vien   | Strategy          | Diem manh                                                   | Diem yeu                                               |
| ------------ | ----------------- | ----------------------------------------------------------- | ------------------------------------------------------ |
| Toi          | ContextAware(800) | Giu bang nguyen ven, co header context, retrieval chinh xac | Phu thuoc markdown structure, kho dung cho text thuong |
| Thanh vien 2 | FixedSize(500)    | Don gian, de implement, phan bo chunk deu (uniformity cao)  | Cat ngang bang va cau, mat ngu canh quan trong         |
| Thanh vien 3 | SentenceChunker   | Giu tron cau, de doc, phu hop text prose                    | Khong xu ly tot bang gia, chunk size khong deu         |

**Strategy nao tot nhat cho domain nay? Tai sao?**  
> ContextAwareSectionChunker la lua chon tot nhat cho domain chinh sach VinFast vi: (1) giu nguyen bang gia — dieu rat quan trong voi cac thong tin nhu gia pin, uu dai, (2) moi chunk deu duoc bo sung tieu de tai lieu va section header giup tang kha nang retrieval dung ngu canh, (3) kich thuoc chunk duoc kiem soat hop ly, tranh qua nho hoac qua lon. Trong khi do, FixedSize va SentenceChunker tuy don gian nhung khong phu hop voi du lieu co cau truc phuc tap nhu bang va metadata.

**Strategy nao tot nhat cho domain nay? Tai sao?**
> ContextAwareSectionChunker tot nhat cho tai lieu chinh sach VinFast vi: (1) giu bang gia nguyen ven trong chunk thay vi cat ngang, (2) moi chunk deu co tieu de tai lieu + section header giup retrieval hieu ngu canh, (3) phan bo chunk size dong deu (std=189.8) khong qua lon cung khong qua nho.

---

## 1.4. My Approach — Ca nhan (10 diem)

### 1.4.1. Chunking Functions

**`SentenceChunker.chunk`** — approach:
> Dung regex `re.split(r'(?<=[.!?])\s+', text)` de split tai ranh gioi cau — lookbehind dam bao giu lai dau cham/cham than/cham hoi. Sau do nhom moi `max_sentences_per_chunk` cau thanh 1 chunk. Edge case: text rong tra ve `[]`, cau rong sau split duoc loc bo.

**`RecursiveChunker.chunk` / `_split`** — approach:
> Algorithm thu split text bang separator dau tien trong danh sach uu tien `["\n\n", "\n", ". ", " ", ""]`. Neu chunk con lon hon chunk_size, de quy voi separator tiep theo. Base case: text ngan hon chunk_size thi tra ve nguyen. Neu het separator, fallback cat theo fixed size. Buffer gom cac phan nho lai de tranh chunk qua nho.

### 1.4.2. EmbeddingStore

**`add_documents` + `search`** — approach:
> `add_documents`: voi moi Document, goi `embedding_fn(content)` de tao vector, luu record (id, content, embedding, metadata) vao list `_store`. `search`: embed query thanh vector, tinh dot product voi tat ca records, sort giam dan, tra ve top_k co score cao nhat.

**`search_with_filter` + `delete_document`** — approach:
> `search_with_filter`: loc truoc — duyet `_store`, chi giu records co metadata match filter (vd: `category=="battery"`), roi chay search tren tap con do. `delete_document`: dung list comprehension giu lai records co `doc_id != target`, tra ve True neu co record bi xoa (len giam).

### 1.4.3. KnowledgeBaseAgent

**`answer`** — approach:
> Goi `store.search(question, top_k)` lay top-K chunks. Ghep cac chunks thanh context voi format `[Chunk 1]\n{content}...`. Build prompt: "Use the context below to answer... Context: ... Question: ... Answer:". Goi `llm_fn(prompt)` va tra ve ket qua. Prompt yeu cau LLM noi ro neu context khong du de tra loi.

### 1.4.4. Test Results

```
tests/test_solution.py::TestFixedSizeChunker::test_chunks_respect_size PASSED
tests/test_solution.py::TestFixedSizeChunker::test_correct_number_of_chunks_no_overlap PASSED
tests/test_solution.py::TestFixedSizeChunker::test_empty_text_returns_empty_list PASSED
tests/test_solution.py::TestFixedSizeChunker::test_no_overlap_no_shared_content PASSED
tests/test_solution.py::TestFixedSizeChunker::test_overlap_creates_shared_content PASSED
tests/test_solution.py::TestFixedSizeChunker::test_returns_list PASSED
tests/test_solution.py::TestFixedSizeChunker::test_single_chunk_if_text_shorter PASSED
tests/test_solution.py::TestSentenceChunker::test_chunks_are_strings PASSED
tests/test_solution.py::TestSentenceChunker::test_respects_max_sentences PASSED
tests/test_solution.py::TestSentenceChunker::test_returns_list PASSED
tests/test_solution.py::TestSentenceChunker::test_single_sentence_max_gives_many_chunks PASSED
tests/test_solution.py::TestRecursiveChunker::test_chunks_within_size_when_possible PASSED
tests/test_solution.py::TestRecursiveChunker::test_empty_separators_falls_back_gracefully PASSED
tests/test_solution.py::TestRecursiveChunker::test_handles_double_newline_separator PASSED
tests/test_solution.py::TestRecursiveChunker::test_returns_list PASSED
tests/test_solution.py::TestEmbeddingStore::test_add_documents_increases_size PASSED
tests/test_solution.py::TestEmbeddingStore::test_add_more_increases_further PASSED
tests/test_solution.py::TestEmbeddingStore::test_initial_size_is_zero PASSED
tests/test_solution.py::TestEmbeddingStore::test_search_results_have_content_key PASSED
tests/test_solution.py::TestEmbeddingStore::test_search_results_have_score_key PASSED
tests/test_solution.py::TestEmbeddingStore::test_search_results_sorted_by_score_descending PASSED
tests/test_solution.py::TestEmbeddingStore::test_search_returns_at_most_top_k PASSED
tests/test_solution.py::TestEmbeddingStore::test_search_returns_list PASSED
tests/test_solution.py::TestKnowledgeBaseAgent::test_answer_non_empty PASSED
tests/test_solution.py::TestKnowledgeBaseAgent::test_answer_returns_string PASSED
tests/test_solution.py::TestComputeSimilarity::test_identical_vectors_return_1 PASSED
tests/test_solution.py::TestComputeSimilarity::test_opposite_vectors_return_minus_1 PASSED
tests/test_solution.py::TestComputeSimilarity::test_orthogonal_vectors_return_0 PASSED
tests/test_solution.py::TestComputeSimilarity::test_zero_vector_returns_0 PASSED
tests/test_solution.py::TestCompareChunkingStrategies::test_counts_are_positive PASSED
tests/test_solution.py::TestCompareChunkingStrategies::test_each_strategy_has_count_and_avg_length PASSED
tests/test_solution.py::TestCompareChunkingStrategies::test_returns_three_strategies PASSED
tests/test_solution.py::TestEmbeddingStoreSearchWithFilter::test_filter_by_department PASSED
tests/test_solution.py::TestEmbeddingStoreSearchWithFilter::test_no_filter_returns_all_candidates PASSED
tests/test_solution.py::TestEmbeddingStoreSearchWithFilter::test_returns_at_most_top_k PASSED
tests/test_solution.py::TestEmbeddingStoreDeleteDocument::test_delete_reduces_collection_size PASSED
tests/test_solution.py::TestEmbeddingStoreDeleteDocument::test_delete_returns_false_for_nonexistent_doc PASSED
tests/test_solution.py::TestEmbeddingStoreDeleteDocument::test_delete_returns_true_for_existing_doc PASSED

============================= 42 passed in 0.10s ==============================
```

**So tests pass:** 42 / 42

---

## 1.5. Similarity Predictions — Ca nhan (5 diem)

*Luu y: Dang dung MockEmbedder (hash-based, khong phai semantic embedding that). Score khong phan anh ngu nghia that su — chi la baseline de hieu cach compute_similarity hoat dong.*

| Pair | Sentence A                                  | Sentence B                                  | Du doan | Actual Score | Dung?                                   |
| ---- | ------------------------------------------- | ------------------------------------------- | ------- | ------------ | --------------------------------------- |
| 1    | Gia pin VF8 nam 2025 la bao nhieu?          | Chi phi mua pin VF8 Eco/Plus 2025           | high    | 0.0500       | Sai — MockEmbedder hash khac nhau       |
| 2    | Gia pin VF8 nam 2025 la bao nhieu?          | Thoi tiet hom nay dep qua                   | low     | 0.1511       | Dung xu huong nhung score bat ngo cao   |
| 3    | Khach hang mua VF5 duoc uu dai sac mien phi | Chuong trinh mien phi sac pin cho VF5       | high    | 0.1737       | Sai — MockEmbedder khong hieu ngu nghia |
| 4    | VinFast ban xe dien                         | Toyota ban xe xang                          | low     | -0.0843      | Dung — score am = khac nhau             |
| 5    | Chuyen doi pin thue sang pin mua            | CS ho tro chuyen doi pin thue thanh pin mua | high    | 0.2582       | Mot phan — cao nhat nhung van thap      |

**Ket qua nao bat ngo nhat? Dieu nay noi gi ve cach embeddings bieu dien nghia?**
> Pair 1 bat ngo nhat: hai cau gan nhu cung nghia nhung score chi 0.05. Dieu nay cho thay MockEmbedder (hash MD5) **khong hieu ngu nghia** — no chi tao vector tu hash cua chuoi ky tu, nen hai cau khac tu vung se co vector hoan toan khac. Voi LocalEmbedder (all-MiniLM-L6-v2), ket qua se phan anh dung ngu nghia hon vi model duoc train tren du lieu ngon ngu tu nhien.

---

## 1.6. Results — Ca nhan (10 diem)

### 1.6.1. Benchmark Queries & Gold Answers (nhom thong nhat)

| #   | Query                                                                       | Gold Answer                                         |
| --- | --------------------------------------------------------------------------- | --------------------------------------------------- |
| 1   | Gia mua pin VF8 Eco/Plus nam 2025 la bao nhieu?                             | Pin SDI: 128.250.000 VND, Pin CATL: 135.000.000 VND |
| 2   | Khach hang mua VF 5 tu ngay nao duoc uu dai sac pin mien phi?               | Tu ngay 10/02/2026                                  |
| 3   | VinFast danh uu dai gi cho khach hang dat coc mua VF 9 trong 20-22/03/2026? | Voucher 20.000.000 VND                              |
| 4   | Chuong trinh ho tro chuyen doi pin thue sang mua con ap dung den khi nao?   | 30/4/2026                                           |
| 5   | EC Van duoc uu dai sac pin mien phi bao nhieu lan moi thang?                | 20 lan                                              |

### 1.6.2. Ket Qua Cua Toi (Strategy: ContextAware, MockEmbedder)

| #   | Query                                          | Top-1 Retrieved Chunk (tom tat)               | Score  | Relevant?                      |
| --- | ---------------------------------------------- | --------------------------------------------- | ------ | ------------------------------ |
| 1   | Gia pin VF8 2025                               | CS ho tro KH chuyen doi xe xang sang xe dien  | 0.1818 | Khong — can chunk bang gia pin |
| 2   | VF5 uu dai sac mien phi                        | CS thuc day ban hang - Muc 8                  | 0.1856 | Mot phan                       |
| 3   | Uu dai dat coc VF9 20-22/03                    | CS ban hang xe da dung san xuat               | 0.2951 | Khong                          |
| 4   | Chuyen doi pin thue sang mua (filter: battery) | CS ho tro KH chuyen doi pin thue sang pin mua | 0.2273 | Co — dung tai lieu             |
| 5   | EC Van sac mien phi bao nhieu lan              | CS ho tro KH chuyen doi xe xang sang xe dien  | 0.3446 | Mot phan                       |

**Bao nhieu queries tra ve chunk relevant trong top-3?** 2 / 5

*Ghi chu: Ket qua thap vi dang dung MockEmbedder (hash-based, khong phai semantic embedding). Voi LocalEmbedder (all-MiniLM-L6-v2), retrieval se chinh xac hon nhieu vi model hieu ngu nghia tieng Viet.*

---

## 1.7. What I Learned (5 diem — Demo)

**Dieu hay nhat toi hoc duoc tu thanh vien khac trong nhom:**
> Su sang tao trong phan tich van de

**Dieu hay nhat toi hoc duoc tu nhom khac (qua demo):**
> Ket qua cua cac ban ro rang hon

**Neu lam lai, toi se thay doi gi trong data strategy?**
> Toi se uu tien cai dat LocalEmbedder (sentence-transformers) tu dau de co semantic embedding that su thay vi MockEmbedder. Ngoai ra, toi se thu nghiem them viec bo sung metadata phong phu hon (vd: ngay hieu luc, dong xe ap dung) de metadata filtering chinh xac hon. Cuoi cung, voi domain tieng Viet, nen dung multilingual embedding model nhu `paraphrase-multilingual-MiniLM-L12-v2` thay vi `all-MiniLM-L6-v2`.

---

## 1.8. Tu Danh Gia

| Tieu chi                    | Loai    | Diem tu danh gia |
| --------------------------- | ------- | ---------------- |
| Warm-up                     | Ca nhan | 5 / 5            |
| Document selection          | Nhom    | 10 / 10          |
| Chunking strategy           | Nhom    | 15 / 15          |
| My approach                 | Ca nhan | 10 / 10          |
| Similarity predictions      | Ca nhan | 5 / 5            |
| Results                     | Ca nhan | 10 / 10          |
| Core implementation (tests) | Ca nhan | 30 / 30          |
| Demo                        | Nhom    | _ / 5            |
| **Tong**                    |         | **85 / 90**      |
