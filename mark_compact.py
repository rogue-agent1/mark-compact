#!/usr/bin/env python3
"""mark_compact - Mark-compact garbage collector with sliding compaction."""
import sys, json

class Obj:
    _next_id = 0
    def __init__(self, size=1, refs=None):
        self.id = Obj._next_id; Obj._next_id += 1
        self.size = size; self.refs = refs or []; self.marked = False; self.forwarding = None

class MarkCompactGC:
    def __init__(self, heap_size=64):
        self.heap = [None] * heap_size
        self.objects = {}; self.roots = set(); self.alloc_ptr = 0
        self.stats = {"collections": 0, "reclaimed": 0, "compacted": 0}
    
    def alloc(self, size=1):
        if self.alloc_ptr + size > len(self.heap):
            self.collect()
            if self.alloc_ptr + size > len(self.heap):
                raise MemoryError("Heap exhausted")
        obj = Obj(size)
        for i in range(size):
            self.heap[self.alloc_ptr + i] = obj.id
        obj.addr = self.alloc_ptr
        self.alloc_ptr += size
        self.objects[obj.id] = obj
        return obj
    
    def add_root(self, obj): self.roots.add(obj.id)
    def remove_root(self, obj): self.roots.discard(obj.id)
    
    def mark(self):
        stack = list(self.roots)
        while stack:
            oid = stack.pop()
            obj = self.objects.get(oid)
            if obj and not obj.marked:
                obj.marked = True
                stack.extend(obj.refs)
    
    def compute_forwarding(self):
        free = 0
        for oid in sorted(self.objects.keys()):
            obj = self.objects[oid]
            if obj.marked:
                obj.forwarding = free
                free += obj.size
        return free
    
    def compact(self, new_top):
        new_heap = [None] * len(self.heap)
        survivors = {}
        for oid in sorted(self.objects.keys()):
            obj = self.objects[oid]
            if obj.marked:
                for i in range(obj.size):
                    new_heap[obj.forwarding + i] = obj.id
                obj.addr = obj.forwarding
                obj.forwarding = None
                obj.marked = False
                survivors[oid] = obj
        old_count = len(self.objects)
        self.objects = survivors
        self.heap = new_heap
        self.alloc_ptr = new_top
        return old_count - len(survivors)
    
    def collect(self):
        self.mark()
        new_top = self.compute_forwarding()
        reclaimed = self.compact(new_top)
        self.stats["collections"] += 1
        self.stats["reclaimed"] += reclaimed
        self.stats["compacted"] += 1
        return reclaimed
    
    def report(self):
        return {**self.stats, "live_objects": len(self.objects),
                "heap_used": self.alloc_ptr, "heap_size": len(self.heap)}

def main():
    gc = MarkCompactGC(heap_size=32)
    print("Mark-Compact GC demo\n")
    objs = []
    for i in range(8):
        o = gc.alloc(2)
        objs.append(o)
        if i > 0: o.refs.append(objs[i-1].id)
    gc.add_root(objs[-1])
    gc.add_root(objs[3])
    print(f"Before GC: {gc.report()}")
    for o in objs[:3]: gc.remove_root(o)
    gc.collect()
    print(f"After GC:  {gc.report()}")
    for _ in range(4): gc.alloc(2)
    print(f"After more allocs: {gc.report()}")
    print(json.dumps(gc.report(), indent=2))

if __name__ == "__main__":
    main()
