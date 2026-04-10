"""
Web Dashboard for Benchmark Runner
Flask app để chạy benchmark queries và hiển thị kết quả
"""

from flask import Flask, render_template, request, jsonify
from src import (
    Document,
    EmbeddingStore,
    ContextAwareSectionChunker,
    SectionChunker,
    FixedSizeChunker,
    RecursiveChunker,
    HybridChunker,
    MockEmbedder,
)

try:
    from src import LocalEmbedder
    # Test if sentence_transformers is actually importable
    import sentence_transformers  # noqa: F401
    _HAS_LOCAL_EMBEDDER = True
except Exception:
    _HAS_LOCAL_EMBEDDER = False
import os
import json
import statistics

# Initialize Flask app
app = Flask(__name__)

# Global stores for each strategy
stores = {}
global_strategy = "section"

QUERIES = [
    {
        "id": 1,
        "text": "Giá mua pin VF8 Eco/Plus năm 2025 là bao nhiêu?",
        "expected": "Pin SDI: 128.250.000 VNĐ, Pin CATL: 135.000.000 VNĐ",
        "filter": None,
        "difficulty": "Dễ"
    },
    {
        "id": 2,
        "text": "Khách hàng mua VF 5 từ ngày nào được ưu đãi sạc pin miễn phí?",
        "expected": "từ ngày 10/02/2026",
        "filter": None,
        "difficulty": "Trung bình"
    },
    {
        "id": 3,
        "text": "VinFast dành ưu đãi gì cho khách hàng đặt cọc mua VF 9 trong 20-22/03/2026?",
        "expected": "Voucher 20.000.000 VNĐ",
        "filter": None,
        "difficulty": "Trung bình"
    },
    {
        "id": 4,
        "text": "Chương trình hỗ trợ chuyển đổi pin thuê sang mua còn áp dụng đến khi nào?",
        "expected": "30/4/2026",
        "filter": {"category": "battery"},
        "difficulty": "Khó (metadata)"
    },
    {
        "id": 5,
        "text": "EC Van được ưu đãi sạc pin miễn phí bao nhiêu lần mỗi tháng?",
        "expected": "20 lần",
        "filter": None,
        "difficulty": "Dễ"
    }
]


def load_documents(strategy="section"):
    """Load and chunk documents for a specific strategy"""
    # Choose chunker
    chunkers = {
        "section": SectionChunker(),
        "fixed": FixedSizeChunker(chunk_size=500),
        "recursive": RecursiveChunker(chunk_size=500),
        "hybrid": HybridChunker(chunk_size=500),
        "custom": ContextAwareSectionChunker(chunk_size=800),
    }
    chunker = chunkers.get(strategy, SectionChunker())
    
    # Create store with LocalEmbedder (fallback to MockEmbedder)
    if _HAS_LOCAL_EMBEDDER:
        embedder = LocalEmbedder()
    else:
        embedder = MockEmbedder()
    store = EmbeddingStore(embedding_fn=embedder)
    
    docs = [
        "battery_0326.md",
        "charging_ev_0326.md",
        "sales_0326.md",
        "discontinued_models_0326.md",
        "gas_to_ev_0326.md",
        "sales_0426.md",
    ]
    
    for doc_name in docs:
        fpath = f"data/{doc_name}"
        if not os.path.exists(fpath):
            continue
        
        with open(fpath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        chunks = chunker.chunk(content)
        
        # Assign metadata
        if "battery" in doc_name:
            category = "battery"
        elif "charging" in doc_name:
            category = "charging"
        elif "sales" in doc_name:
            category = "sales"
        else:
            category = "other"
        
        chunk_docs = [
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
        
        store.add_documents(chunk_docs)
    
    # Store the loaded data
    stores[strategy] = store
    return store


@app.route('/')
def index():
    """Main page"""
    return render_template('index.html', strategies=["section", "fixed", "recursive", "hybrid", "custom"])


@app.route('/api/switch_strategy', methods=['POST'])
def api_switch_strategy():
    """Switch to different chunking strategy"""
    global global_strategy
    data = request.json
    strategy = data.get('strategy', 'section')
    
    try:
        if strategy not in stores:
            load_documents(strategy)
        
        global_strategy = strategy
        global_store = stores[strategy]
        total_chunks = global_store.get_collection_size()
        return jsonify({
            "status": "success",
            "strategy": strategy,
            "total_chunks": total_chunks,
            "message": f"[OK] {total_chunks} chunks ({strategy})"
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/run_query', methods=['POST'])
def api_run_query():
    """Run a single query"""
    data = request.json
    query_id = data.get('query_id')
    
    global_store = stores.get(global_strategy)
    if not global_store:
        return jsonify({"status": "error", "message": "Store not loaded"}), 400
    
    query = QUERIES[query_id - 1]
    
    try:
        # Run search with or without filter
        if query['filter']:
            results = global_store.search_with_filter(
                query['text'], 
                top_k=3, 
                metadata_filter=query['filter']
            )
        else:
            results = global_store.search(query['text'], top_k=3)
        
        # Format results
        formatted_results = []
        for i, result in enumerate(results, 1):
            formatted_results.append({
                "rank": i,
                "score": round(result.get('score', 0), 4),
                "content": result['content'][:100] + "..." if len(result['content']) > 100 else result['content'],
                "doc_id": result.get('doc_id', 'N/A'),
                "category": result.get('metadata', {}).get('category', 'N/A')
            })
        
        return jsonify({
            "status": "success",
            "query_id": query_id,
            "query_text": query['text'],
            "expected": query['expected'],
            "difficulty": query['difficulty'],
            "use_metadata": query['filter'] is not None,
            "results": formatted_results
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/run_all', methods=['POST'])
def api_run_all():
    """Run all 5 queries on current strategy"""
    global_store = stores.get(global_strategy)
    if not global_store:
        return jsonify({"status": "error", "message": "Store not loaded"}), 400
    
    all_results = []
    
    try:
        for query in QUERIES:
            if query['filter']:
                results = global_store.search_with_filter(
                    query['text'], 
                    top_k=3, 
                    metadata_filter=query['filter']
                )
            else:
                results = global_store.search(query['text'], top_k=3)
            
            formatted_results = []
            for i, result in enumerate(results, 1):
                formatted_results.append({
                    "rank": i,
                    "score": round(result.get('score', 0), 4),
                    "content": result['content'][:80] + "..." if len(result['content']) > 80 else result['content'],
                    "category": result.get('metadata', {}).get('category', 'N/A')
                })
            
            all_results.append({
                "query_id": query['id'],
                "text": query['text'],
                "expected": query['expected'],
                "difficulty": query['difficulty'],
                "results": formatted_results
            })
        
        return jsonify({
            "status": "success",
            "strategy": global_strategy,
            "queries": all_results
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/compare_all', methods=['POST'])
def api_compare_all():
    """Compare all 4 strategies on a single query"""
    data = request.json
    query_id = data.get('query_id')
    query = QUERIES[query_id - 1]
    
    comparison_results = {}
    strategies_to_test = ["section", "fixed", "recursive", "hybrid", "custom"]
    
    try:
        for strategy in strategies_to_test:
            if strategy not in stores:
                load_documents(strategy)
            
            store = stores[strategy]
            
            if query['filter']:
                results = store.search_with_filter(
                    query['text'], 
                    top_k=3, 
                    metadata_filter=query['filter']
                )
            else:
                results = store.search(query['text'], top_k=3)
            
            formatted_results = []
            for i, result in enumerate(results, 1):
                formatted_results.append({
                    "rank": i,
                    "score": round(result.get('score', 0), 4),
                    "content": result['content'][:80] + "..." if len(result['content']) > 80 else result['content'],
                    "category": result.get('metadata', {}).get('category', 'N/A')
                })
            
            comparison_results[strategy] = {
                "total_chunks": store.get_collection_size(),
                "results": formatted_results
            }
        
        return jsonify({
            "status": "success",
            "query_id": query_id,
            "query_text": query['text'],
            "expected": query['expected'],
            "difficulty": query['difficulty'],
            "use_metadata": query['filter'] is not None,
            "comparison": comparison_results
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/chunk_stats', methods=['GET'])
def api_chunk_stats():
    """Return chunk size statistics for all strategies."""
    from src.chunking import SentenceChunker

    chunkers = {
        "section": SectionChunker(),
        "fixed": FixedSizeChunker(chunk_size=500, overlap=50),
        "recursive": RecursiveChunker(chunk_size=500),
        "hybrid": HybridChunker(chunk_size=500),
        "custom": ContextAwareSectionChunker(chunk_size=800),
    }

    doc_files = [
        "data/battery_0326.md",
        "data/charging_ev_0326.md",
        "data/sales_0326.md",
        "data/discontinued_models_0326.md",
        "data/gas_to_ev_0326.md",
        "data/sales_0426.md",
    ]

    results = {}
    for name, chunker in chunkers.items():
        all_chunks = []
        for fpath in doc_files:
            if not os.path.exists(fpath):
                continue
            with open(fpath, 'r', encoding='utf-8') as f:
                text = f.read()
            all_chunks.extend(chunker.chunk(text))

        lengths = [len(c) for c in all_chunks]
        if lengths:
            std = round(statistics.stdev(lengths), 1) if len(lengths) > 1 else 0
            results[name] = {
                "count": len(lengths),
                "avg_length": round(sum(lengths) / len(lengths)),
                "min_length": min(lengths),
                "max_length": max(lengths),
                "std": std,
            }

    return jsonify({"status": "success", "stats": results})


if __name__ == '__main__':
    print("[*] Initializing Benchmark Dashboard...")

    # Preload all 4 strategies
    for strategy in ["section", "fixed", "recursive", "hybrid", "custom"]:
        print(f"[~] Loading documents with '{strategy}' strategy...")
        store = load_documents(strategy)
        chunks = store.get_collection_size()
        print(f"   [OK] {chunks} chunks ({strategy})")

    print("\n[*] Starting Flask app on http://localhost:5000")
    print("[*] Open browser and visit: http://localhost:5000\n")
    app.run(debug=True, port=5000)
