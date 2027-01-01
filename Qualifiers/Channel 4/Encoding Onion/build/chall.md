# Encoding Onion

Our incident response team intercepted an anomalous transmission artifact (`output.txt`) from an internal development workstation.

According to internal chat logs, junior security engineer **Devon Vance** (known across developer communities under the handle `devon-vance-sec`) had been experimenting with a novel "unbreakable" multi-stage layered encoding concept. Before abruptly heading offline, he bragged to his teammates:

> *"Good luck reading my secret transmission without the pipeline! I committed the full multi-stage build specification for my `encoding-onion-pipeline` project to my public GitHub account so I wouldn't lose the pipeline parameters. Even if someone intercepts the ciphertext, they would have to unpeel all 100 layers in exact reverse order to get anything readable!"*

We have Devon's encoded ciphertext in `output.txt`, but we need the exact pipeline transformation stages to decode it.

Investigate Devon's public footprint, locate his repository build specification, and reverse the 100 encoding layers to recover the original flag.

---

**Flag Format:** `L3m0n{...}`  
**Files Provided:** `output.txt`
