# Third-party notices

Local PII Shield uses the following third-party components. Licenses were taken from official package/model metadata on 2026-11-09 (details, versions and open concerns: `docs/LICENSE_AUDIT.md`). No third-party code or weights are stored in this repository; they are installed or downloaded locally.

## Model weights (downloaded to `models/`, not redistributed)
| Component | Version / revision | License | Source |
|---|---|---|---|
| GLiNER multi v2.1 (`urchade/gliner_multi-v2.1`) | `443d26d654e0324125a96bebd8e796c14ff2efe6` | Apache-2.0 | https://huggingface.co/urchade/gliner_multi-v2.1 |
| mDeBERTa-v3 base tokenizer/config (`microsoft/mdeberta-v3-base`) | `a0484667b22365f84929a935b5e50a51f71f159d` | MIT | https://huggingface.co/microsoft/mdeberta-v3-base |
| spaCy `en_core_web_sm` (research comparator only) | 3.8.0 | MIT (training data includes OntoNotes 5, see audit C5) | https://github.com/explosion/spacy-models |

## Python packages — app/model environment (`requirements-w04.lock.txt`)
gliner 0.2.30 (Apache-2.0) · torch 2.15.0+cpu (Apache-2.0, BSD-2/3-Clause, BSL-1.0, ISC, MIT, Zlib; **Windows wheel bundles Intel MKL/OpenMP runtimes — open decision D21**) · transformers 5.22.2 (Apache-2.0) · huggingface_hub 2.4.0 (Apache-2.0) · hf-xet 1.8.0 (Apache-2.0) · tokenizers 0.23.3 (Apache-2.0) · safetensors 0.8.0 (Apache-2.0) · sentencepiece 0.2.3 (Apache-2.0) · protobuf 7.36.2 (BSD-3-Clause) · numpy 2.5.4 (BSD-3-Clause and others) · tqdm 4.70.1 (MPL-2.0 AND MIT) · regex (Apache-2.0 AND CNRI-Python) · and the remaining transitive packages listed in the lock file, all reporting OSI licenses.

## Python packages — research comparator environment (`requirements-presidio.lock.txt`)
presidio-analyzer 2.2.366 (MIT) · spaCy 3.8.18 (MIT) · phonenumbers (Apache-2.0) · pydantic (MIT) · and transitive packages in the lock file, all reporting OSI licenses.

## Runtime tools (not bundled)
Python 3.12 (PSF-2.0) · Node.js (MIT, used only to run UI unit tests) · Git (GPL-2.0, development only).

The project's own source-code license has **not been chosen yet** (owner decision; plan default MIT).
