from src import ChunkingStrategyComparator, SectionChunker

# Test comparison
text = open('data/battery_0326.md', 'r', encoding='utf-8').read()

# Built-in strategies
baseline = ChunkingStrategyComparator().compare(text, chunk_size=500)

# Custom strategy
section_chunker = SectionChunker()
section_chunks = section_chunker.chunk(text)
section_stats = {
    "count": len(section_chunks),
    "avg_length": sum(len(c) for c in section_chunks) / len(section_chunks) if section_chunks else 0,
}

print("=== 📊 Chunking Strategy Comparison ===")
print(f"{'Strategy':<15} {'Count':>6} {'Avg Length':>12} {'Max Length':>12}")
print("-" * 50)

for strategy, stats in baseline.items():
    print(f"{strategy:<15} {stats['count']:>6} {stats['avg_length']:>12.0f} {stats['max_length']:>12.0f}")

print(f"{'section':<15} {section_stats['count']:>6} {section_stats['avg_length']:>12.0f} {'-':>12}")
print()

# Show section chunks
print("=== Section Chunks ===")
for i, chunk in enumerate(section_chunks):
    lines = chunk.split('\n')
    header = lines[0] if lines else "N/A"
    print(f"{i+1}. {header[:60]:<60} ({len(chunk):>5} chars)")
