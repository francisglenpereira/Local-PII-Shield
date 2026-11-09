# License audit (W01)

- **Date:** 2026-11-09. **Owner:** solo owner (D05). **Status:** Reviewed by agent from authoritative metadata; owner/advisor sign-off pending.
- **Policy (D02, plan §3.1/§4):** every REQUIRED runtime component and model weight must be open-source / openly licensed (OSI-approved or equivalent permissive). Non-commercial (e.g. CC-BY-NC) checkpoints are forbidden.
- **Method:** Hugging Face Hub model API (`https://huggingface.co/api/models/<id>`) and pinned raw files; PyPI JSON API (`https://pypi.org/pypi/<pkg>/json`: `license_expression` / `license` / classifiers). Post-install metadata check of the actual environment is in §4.
- **Not legal advice.** Metadata can be wrong; re-verify before any public release (plan §4.1).

## 1. Model checkpoints

| Item | Exact ID / revision | License (source) | Verdict |
|---|---|---|---|
| GLiNER checkpoint | `urchade/gliner_multi-v2.1` @ `443d26d654e0324125a96bebd8e796c14ff2efe6` (lastModified 2025-12-08) | `apache-2.0` (HF tag `license:apache-2.0` and model-card `cardData.license`); not gated, not private | **APPROVED** |
| Weights file | `model.safetensors`, 1,155,830,112 bytes, SHA-256 `2100142f31627531497850659dcb3821c99d5e71c08a8e01a98e4b11ef32a199` (HF `X-Linked-ETag`) | same | **APPROVED**; use safetensors only, never `pytorch_model.bin` (pickle) |
| Base encoder (named in `gliner_config.json` → `"model_name": "microsoft/mdeberta-v3-base"`) | `microsoft/mdeberta-v3-base` @ `a0484667b22365f84929a935b5e50a51f71f159d` | `mit` (HF tag + card) | **APPROVED** (config/tokenizer files may be fetched by the loader) |
| Forbidden | `urchade/gliner_multi` (older) | CC-BY-NC-4.0 per plan §4 | **FORBIDDEN** — never load |

URLs: https://huggingface.co/urchade/gliner_multi-v2.1 · https://huggingface.co/microsoft/mdeberta-v3-base · https://github.com/urchade/GLiNER

## 2. Python packages for W04 (GLiNER CPU)

| Package | Pinned version | License (PyPI) | Notes |
|---|---|---|---|
| gliner | 0.2.30 | Apache-2.0 | requires `torch>=2.0.0`, `transformers>=4.51.3,<5.23.0`, `huggingface_hub>=0.21.4`, numpy, packaging, safetensors, tqdm, sentencepiece; py>=3.10 |
| torch | 2.15.0 (`cp312-win_amd64` wheel exists; PyPI Windows wheel is CPU-only) | Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND ISC AND MIT AND Zlib | see concern C1 |
| transformers | 5.22.2 | Apache 2.0 | within gliner's `<5.23.0` bound |
| huggingface-hub | resolved by pip (latest 2.4.0) | Apache-2.0 | sends usage telemetry unless disabled → concern C2 |
| tokenizers | resolved (latest 0.23.3) | Apache-2.0 (classifier) | |
| safetensors | resolved (latest 0.8.0) | Apache-2.0 (classifier) | |
| sentencepiece | resolved (latest 0.2.3) | Apache-2.0 | |
| numpy | resolved (latest 2.5.4) | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | |
| tqdm | resolved (latest 4.70.1) | MPL-2.0 AND MIT | MPL-2.0 is OSI weak copyleft; unmodified use is fine |
| packaging / regex / PyYAML | resolved | Apache-2.0 OR BSD-2-Clause / Apache-2.0 AND CNRI-Python / MIT | |
| onnxruntime | **not installed** (optional GLiNER extra) | MIT | not needed for PyTorch CPU path |

## 3. Presidio baseline (W07; audit only, NOT installed in this work package)

| Package | Version seen | License | Notes |
|---|---|---|---|
| presidio-analyzer | 2.2.366 (py>=3.11,<3.15) | MIT | authoritative repo `https://github.com/data-privacy-stack/presidio` (plan §4) |
| spacy | 3.8.18 | MIT | required by Presidio; spaCy language models need their own per-model license check at W07 |
| phonenumbers / pydantic / regex / pyyaml / click | 9.0.43 / 2.14.3 / … | Apache-2.0 / MIT / Apache-2.0 AND CNRI-Python / MIT / BSD-3-Clause (classifier) | |

Verdict: **license-compatible**; install and spaCy model choice deferred to W07.

## 4. Post-install verification (actual `.venv`)
_Filled in by W04 from `importlib.metadata` of the installed environment._

## 5. Concerns

| ID | Concern | Status / mitigation |
|---|---|---|
| C1 | Windows PyTorch wheels have historically bundled Intel runtime libraries (MKL / OpenMP) whose licenses are free-to-redistribute but not OSI open source. Torch's own PyPI expression lists only OSI licenses. | **OPEN** — inspect `torch/lib` after install (§4). If present, record for advisor; the Linux setup (plan §4: "all commands must also work on Linux") is the fully-OSS path. Not a paid or cloud dependency. |
| C2 | `huggingface_hub` sends anonymous usage telemetry by default and may resolve the model online. | **MITIGATED** in W04 scripts: `HF_HUB_DISABLE_TELEMETRY=1`; after download, load from local snapshot with `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`. |
| C3 | GLiNER may fetch base-encoder (`microsoft/mdeberta-v3-base`) config/tokenizer files; it must not need the encoder's separate ~1 GB weights. | **CHECK** in W04 by listing the local cache. |
| C4 | Package versions above are very recent (released Oct–Nov 2026). | Pinned exactly in `requirements-w04.txt`; re-run audit on upgrade. |

## 6. Verdict
**W01 PASS (pre-install):** the approved checkpoint, its base encoder and all direct required packages carry OSI-approved licenses (Apache-2.0 / MIT / BSD family / MPL-2.0). No paid, gated or non-commercial component is required. C1 remains open pending post-install inspection.
