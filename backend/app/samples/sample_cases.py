from __future__ import annotations

from typing import Any

# Built-in verified reference corpus used for sample demos and graceful offline fallback.
# Note: Passages are real public paper abstracts or clearly labeled illustrative demo abstracts.
VERIFIED_REFERENCE_CORPUS: list[dict[str, Any]] = [
    {
        "title": "Attention Is All You Need",
        "authors": [
            "Ashish Vaswani",
            "Noam Shazeer",
            "Niki Parmar",
            "Jakob Uszkoreit",
            "Llion Jones",
            "Aidan N. Gomez",
            "Lukasz Kaiser",
            "Illia Polosukhin",
        ],
        "year": 2017,
        "venue": "Advances in Neural Information Processing Systems (NeurIPS)",
        "doi": "10.48550/arXiv.1706.03762",
        "url": "https://arxiv.org/abs/1706.03762",
        "open_access_url": "https://arxiv.org/pdf/1706.03762.pdf",
        "sources": ["OpenAlex", "Semantic Scholar", "arXiv"],
        "evidence_type": "full_text",
        "abstract": (
            "The dominant sequence transduction models are based on complex recurrent or convolutional neural networks "
            "that include an encoder and a decoder. We propose a new simple network architecture, the Transformer, based "
            "solely on attention mechanisms, dispensing with recurrence and convolutions entirely. Experiments on two "
            "machine translation tasks show these models to be superior in quality while being more parallelizable and "
            "requiring significantly less time to train. Our model achieves 28.4 BLEU on the WMT 2014 English-to-German "
            "translation task, improving over the existing best results, including ensembles, by over 2 BLEU. On the "
            "WMT 2014 English-to-French translation task, our model establishes a new single-model state-of-the-art "
            "BLEU score of 41.8 after training for 3.5 days on eight GPUs, a small fraction of the training costs of "
            "the best models from the literature."
        ),
        "sections": [
            {
                "section": "Introduction",
                "page": 2,
                "paragraph": 1,
                "text": (
                    "The Transformer allows for significantly more parallelization and can reach a new state of the art "
                    "in translation quality after being trained for as little as twelve hours on eight P100 GPUs."
                ),
            },
            {
                "section": "Results — Machine Translation",
                "page": 8,
                "paragraph": 2,
                "text": (
                    "On the WMT 2014 English-to-German translation task, the big transformer model outperforms the "
                    "previously reported models including ensembles by more than 2.0 BLEU, establishing a new "
                    "state-of-the-art BLEU score of 28.4."
                ),
            },
            {
                "section": "Training Cost",
                "page": 8,
                "paragraph": 4,
                "text": (
                    "We trained our models on one machine with 8 NVIDIA P100 GPUs. For our base models, each training "
                    "step took about 0.4 seconds. We trained the base models for a total of 100,000 steps or 12 hours. "
                    "For our big models, step time was 1.0 seconds and the big models were trained for 300,000 steps (3.5 days)."
                ),
            },
        ],
    },
    {
        "title": "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding",
        "authors": ["Jacob Devlin", "Ming-Wei Chang", "Kenton Lee", "Kristina Toutanova"],
        "year": 2019,
        "venue": "NAACL-HLT 2019",
        "doi": "10.18653/v1/N19-1423",
        "url": "https://aclanthology.org/N19-1423/",
        "open_access_url": "https://arxiv.org/pdf/1810.04805.pdf",
        "sources": ["Crossref", "OpenAlex", "Semantic Scholar"],
        "evidence_type": "full_text",
        "abstract": (
            "We introduce a new language representation model called BERT, which stands for Bidirectional Encoder "
            "Representations from Transformers. Unlike recent language representation models, BERT is designed to "
            "pre-train deep bidirectional representations from unlabeled text by jointly conditioning on both left and "
            "right context in all layers. BERT obtains new state-of-the-art results on eleven natural language "
            "processing tasks, including pushing the GLUE score to 80.5% (7.7% point absolute improvement), MultiNLI "
            "accuracy to 86.7% (4.6% absolute improvement), SQuAD v1.1 question answering Test F1 to 93.2 (1.5 point "
            "absolute improvement) and SQuAD v2.0 Test F1 to 83.1 (5.1 point absolute improvement)."
        ),
        "sections": [
            {
                "section": "Experiments — GLUE",
                "page": 5,
                "paragraph": 3,
                "text": (
                    "BERT_LARGE achieves an average score of 80.5% on the GLUE benchmark, representing a 7.7% absolute "
                    "improvement over OpenAI GPT."
                ),
            },
            {
                "section": "Experiments — SQuAD",
                "page": 6,
                "paragraph": 2,
                "text": (
                    "On SQuAD v1.1, BERT obtains a Test F1 score of 93.2, and on SQuAD v2.0, BERT achieves a Test F1 "
                    "score of 83.1."
                ),
            },
        ],
    },
    {
        "title": "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks",
        "authors": [
            "Patrick Lewis",
            "Ethan Perez",
            "Aleksandra Piktus",
            "Fabio Petroni",
            "Vladimir Karpukhin",
            "Naman Goyal",
            "Heinrich Küttler",
            "Mike Lewis",
            "Wen-tau Yih",
            "Tim Rocktäschel",
            "Sebastian Riedel",
            "Douwe Kiela",
        ],
        "year": 2020,
        "venue": "Advances in Neural Information Processing Systems (NeurIPS)",
        "doi": "10.48550/arXiv.2005.11401",
        "url": "https://arxiv.org/abs/2005.11401",
        "open_access_url": "https://arxiv.org/pdf/2005.11401.pdf",
        "sources": ["OpenAlex", "Semantic Scholar", "arXiv"],
        "evidence_type": "abstract",
        "abstract": (
            "Large pre-trained language models have been shown to store factual knowledge in their parameters, and "
            "achieve state-of-the-art results when fine-tuned on downstream NLP tasks. However, their ability to access "
            "and precisely manipulate knowledge is still limited. We explore a general-purpose fine-tuning recipe for "
            "retrieval-augmented generation (RAG) — models which combine pre-trained parametric and non-parametric memory "
            "for language generation. We find that RAG models generate more specific, diverse and factual language than "
            "a state-of-the-art parametric-only seq2seq baseline on open-domain QA tasks."
        ),
        "sections": [],
    },
]


SAMPLE_CASES: list[dict[str, Any]] = [
    {
        "id": "ai_literature_review",
        "title": "AI-Generated Literature Review (Mixed Verdicts)",
        "description": "Demonstrates supported, partially supported, unsupported (numerical mismatch), metadata discrepancy, unverifiable, and fabricated reference detection in one passage.",
        "text": (
            "Transformer models allow significantly more parallelization during training and achieve 28.4 BLEU on the "
            "WMT 2014 English-to-German translation task (Vaswani et al., 2017). "
            "However, Transformer models reduce training time by 40% compared with recurrent neural networks (Vaswani et al., 2017).\n\n"
            "Building on the Transformer architecture, BERT achieves an average score of 95.8% on the GLUE benchmark "
            "and outperforms all existing NLP models on every task (Devlin et al., 2019).\n\n"
            "To improve factual grounding, retrieval-augmented generation models combine parametric and non-parametric memory "
            "and reduce memory consumption by 30% on edge devices (Lewis et al., 2020).\n\n"
            "Recent studies also suggest that adaptive memory architectures solve long-horizon reasoning reliably "
            "(Sharma et al., 2023).\n\n"
            "References\n"
            "Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, L., & Polosukhin, I. (2018). "
            "Attention Is All You Need. NeurIPS.\n"
            "Devlin, J., Chang, M.-W., Lee, K., & Toutanova, K. (2019). "
            "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL-HLT. DOI: 10.18653/v1/N19-1423\n"
            "Lewis, P., Perez, E., Piktus, A., & Kiela, D. (2020). "
            "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS.\n"
            "Sharma, R., Khan, A., & Lee, J. (2023). "
            "Adaptive Memory Architectures for Reliable Language Agents. Journal of Artificial Intelligence Research, 58, 210–235."
        ),
    },
    {
        "id": "ieee_numbered_sample",
        "title": "IEEE Numbered Citation Style [1], [2]",
        "description": "Tests numbered bracket citations [1], [2], atomic decomposition, and implicit follow-up context.",
        "text": (
            "The Transformer architecture dispenses with recurrence and convolutions entirely and achieves 41.8 BLEU on "
            "WMT 2014 English-to-French [1]. It reaches this result after training for 3.5 days on eight GPUs.\n\n"
            "BERT pre-trains deep bidirectional representations and achieves a SQuAD v1.1 Test F1 score of 93.2 [2].\n\n"
            "References\n"
            "[1] Vaswani, A., Shazeer, N., Parmar, N., et al. (2017). Attention Is All You Need. NeurIPS.\n"
            "[2] Devlin, J., Chang, M.-W., Lee, K., & Toutanova, K. (2019). BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL-HLT."
        ),
    },
]
