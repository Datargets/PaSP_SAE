# PaSP-SAE

**Pair-Aware Shared–Private Sparse Decomposition for English–Persian Sentence Embeddings**

PaSP-SAE decomposes frozen multilingual E5 sentence embeddings into:

- a **shared sparse code** for cross-lingual semantic information;
- a **private sparse code** for language-specific residual information.

## Main Results

| Metric | Result |
|---|---:|
| Internal MRR | **0.9709 ± 0.0012** |
| External MRR | **0.9601 ± 0.0026** |
| Shared language probe | **57.83%** |
| External shared language probe | **58.34%** |
| Private decoded MRR | **0.0324** |

PaSP-SAE preserves translation retrieval while strongly reducing linear language identifiability in the shared representation.

## Notebooks

- `PaSP_SAE_Main_Training_and_Internal_Evaluation.ipynb`  
  Training, baselines, ablations, and internal evaluation.

- `PaSP_SAE_PostRun_Checkpoint_Analysis.ipynb`  
  Loads saved checkpoints for external evaluation and feature analysis without retraining.

## Model Configuration

- Encoder: `intfloat/multilingual-e5-base`
- Shared dimension: `512`
- Private dimension: `128`
- Shared Top-K: `32`
- Private Top-K: `16`
- Final seeds: `11, 23, 37, 53, 71`

## Repository

Paper: `[PAPER_URL]`  
Code: `https://github.com/[USERNAME]/PaSP-SAE`

## Citation

```bibtex
@article{pasp_sae_2026,
  title={PaSP-SAE: Pair-Aware Shared--Private Sparse Decomposition for Feature-Level Analysis of English--Persian Sentence Embeddings},
  author={[AUTHOR NAMES]},
  year={2026},
  url={https://github.com/[USERNAME]/PaSP-SAE}
}
```

## License

`[LICENSE]`
