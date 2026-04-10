from src import SectionChunker

# Test with battery file
with open('data/battery_0326.md', 'r', encoding='utf-8') as f:
    text = f.read()

chunker = SectionChunker(chunk_size=1000)
chunks = chunker.chunk(text)

print(f"📊 Battery document: {len(chunks)} chunks")
print()
for i, chunk in enumerate(chunks):
    print(f"Chunk {i+1} ({len(chunk)} chars):")
    print(f"  {chunk[:70]}...")
    print()
