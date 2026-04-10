"""
Benchmark Queries Runner — Test Retrieval Strategy
Chạy 5 benchmark queries với strategy của bạn
"""

from src import (
    Document,
    EmbeddingStore,
    SectionChunker,
    FixedSizeChunker,
    RecursiveChunker,
    HybridChunker,
    LocalEmbedder,  # 👈 Real semantic embeddings
)
import os


def load_documents(doc_names, chunker_strategy="section"):
    """Load documents từ data/ và chunk chúng"""
    
    # Dùng LocalEmbedder (SentenceTransformers) cho semantic similarity
    print("⏳ Loading SentenceTransformer model...")
    embedder = LocalEmbedder()
    store = EmbeddingStore(embedding_fn=embedder)
    
    # Map chiến lược
    chunkers = {
        "section": SectionChunker(),
        "fixed": FixedSizeChunker(chunk_size=500),
        "recursive": RecursiveChunker(chunk_size=500),
    }
    chunker = chunkers.get(chunker_strategy, SectionChunker())
    
    print(f"🔧 Using {chunker_strategy} strategy")
    print(f"📚 Loading {len(doc_names)} documents...\n")
    
    for doc_name in doc_names:
        fpath = f"data/{doc_name}"
        if not os.path.exists(fpath):
            print(f"⚠️  Skipped {doc_name} (not found)")
            continue
        
        with open(fpath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        chunks = chunker.chunk(content)
        
        # Gán metadata theo doc_name
        if "battery" in doc_name:
            category = "battery"
        elif "charging" in doc_name:
            category = "charging"
        elif "sales" in doc_name:
            category = "sales"
        else:
            category = "other"
        
        docs = [
            Document(
                id=f"{doc_name}_{i}",
                content=chunk,
                metadata={
                    "category": category,
                    "source_doc": doc_name,
                    "chunk_num": i
                }
            )
            for i, chunk in enumerate(chunks)
        ]
        
        store.add_documents(docs)
        print(f"✅ {doc_name:30s} → {len(chunks):>3d} chunks ({len(content):>6d} chars)")
    
    return store


def run_benchmark(store):
    """Chạy 5 benchmark queries"""
    
    queries = [
        {
            "id": 1,
            "text": "Giá mua pin VF8 Eco/Plus năm 2025 là bao nhiêu?",
            "expected": "Pin SDI: 128.250.000 VNĐ, Pin CATL: 135.000.000 VNĐ",
            "filter": None
        },
        {
            "id": 2,
            "text": "Khách hàng mua VF 5 từ ngày nào được ưu đãi sạc pin miễn phí?",
            "expected": "từ ngày 10/02/2026",
            "filter": None
        },
        {
            "id": 3,
            "text": "VinFast dành ưu đãi gì cho khách hàng đặt cọc mua VF 9 trong 20-22/03/2026?",
            "expected": "Voucher 20.000.000 VNĐ",
            "filter": None
        },
        {
            "id": 4,
            "text": "Chương trình hỗ trợ chuyển đổi pin thuê sang mua còn áp dụng đến khi nào?",
            "expected": "30/4/2026",
            "filter": {"category": "battery"}  # 🔴 METADATA REQUIRED
        },
        {
            "id": 5,
            "text": "EC Van được ưu đãi sạc pin miễn phí bao nhiêu lần mỗi tháng?",
            "expected": "20 lần",
            "filter": None
        }
    ]
    
    print(f"\n{'='*80}")
    print(f"  BENCHMARK QUERIES RESULTS")
    print(f"{'='*80}\n")
    
    for q in queries:
        print(f"Query {q['id']}: {q['text']}")
        print(f"Expected: {q['expected']}")
        
        # Retrieve với hoặc không metadata filter
        if q['filter']:
            results = store.search_with_filter(q['text'], top_k=3, metadata_filter=q['filter'])
            print(f"Filter: {q['filter']} 🔴 METADATA")
        else:
            results = store.search(q['text'], top_k=3)
        
        print(f"Top-3 Results:")
        for i, result in enumerate(results, 1):
            print(f"  {i}. Score={result.get('score', 0):.3f} | {result['content'][:60]}...")
        
        print()


if __name__ == "__main__":
    import sys
    
    # 📝 Chọn strategy từ command line
    strategy = sys.argv[1] if len(sys.argv) > 1 else "section"
    
    print(f"\n🚀 EV Benchmark — Strategy: {strategy.upper()}\n")
    
    # Data files của bạn
    docs = [
        "battery_0326.md",
        "charging_ev_0326.md",
        "sales_0326.md",
        "discontinued_models_0326.md",
        "gas_to_ev_0326.md",
        "sales_0426.md",
    ]
    
    # 1. Load & chunk documents
    store = load_documents(docs, chunker_strategy=strategy)
    print(f"\n📊 Total stored: {store.get_collection_size()} chunks\n")
    
    # 2. Run benchmark
    run_benchmark(store)
