"""Builds config/venues.yaml and config/users.yaml from the master list.

Kept in the repo so the mapping from complete_research_domain_master_list.md to
config is reproducible and reviewable, instead of hand-editing 150 YAML blocks.

Run: python tools/build_config.py
"""

import textwrap

# ---------------------------------------------------------------------------
# Venues named in Part II (conferences/symposia/workshops) and Part III (journals).
# tuple: key, label, full name, kind, tier, openalex id, s2 aliases, search term
# A venue with no openalex id and no s2 alias is resolved by exact-name search on
# the first authenticated run (see src/sources/openalex.py); unresolved venues are
# skipped, never guessed.
# ---------------------------------------------------------------------------

V = [
    # --- general AI / ML ---
    ("neurips", "NeurIPS", "Advances in Neural Information Processing Systems", "conference", 1, "S4363606243", None, None),
    ("icml", "ICML", "International Conference on Machine Learning", "conference", 1, "", ["International Conference on Machine Learning", "ICML"], None),
    ("iclr", "ICLR", "International Conference on Learning Representations", "conference", 1, "", ["International Conference on Learning Representations", "ICLR"], None),
    ("aaai", "AAAI", "AAAI Conference on Artificial Intelligence", "conference", 1, "S4210191458", None, None),
    ("ijcai", "IJCAI", "International Joint Conference on Artificial Intelligence", "conference", 1, "S4306419999", None, None),
    ("aistats", "AISTATS", "International Conference on Artificial Intelligence and Statistics", "conference", 2, "", ["International Conference on Artificial Intelligence and Statistics", "AISTATS"], None),
    ("uai", "UAI", "Conference on Uncertainty in Artificial Intelligence", "conference", 2, "", ["Uncertainty in Artificial Intelligence", "UAI"], None),
    ("ecai", "ECAI", "European Conference on Artificial Intelligence", "conference", 2, "", None, None),
    ("acml", "ACML", "Asian Conference on Machine Learning", "conference", 2, "", None, None),
    ("ijcnn", "IJCNN", "International Joint Conference on Neural Networks", "conference", 2, "", None, None),
    ("colt", "COLT", "Conference on Learning Theory", "conference", 2, "", None, None),
    ("alt", "ALT", "Algorithmic Learning Theory", "conference", 2, "", None, None),

    # --- NLP / IR / web ---
    ("acl", "ACL", "Annual Meeting of the Association for Computational Linguistics", "conference", 1, "S4393915740", None, None),
    ("emnlp", "EMNLP", "Conference on Empirical Methods in Natural Language Processing", "conference", 1, "S4363608991", None, None),
    ("naacl", "NAACL", "North American Chapter of the Association for Computational Linguistics", "conference", 2, "S4363608774", None, None),
    ("eacl", "EACL", "Conference of the European Chapter of the Association for Computational Linguistics", "conference", 2, "S4306418011", None, None),
    ("coling", "COLING", "International Conference on Computational Linguistics", "conference", 2, "S4306419219", None, None),
    ("aacl", "AACL", "Asia-Pacific Chapter of the Association for Computational Linguistics", "conference", 2, "", None, None),
    ("conll", "CoNLL", "Conference on Computational Natural Language Learning", "conference", 2, "", None, None),
    ("sigdial", "SIGDIAL", "Meeting of the Special Interest Group on Discourse and Dialogue", "conference", 2, "", None, None),
    ("findings_acl", "Findings of ACL", 'Findings of the Association for Computational Linguistics: ACL', "conference", 3, "S4363605144", None, None),
    ("findings_naacl", "Findings of NAACL", 'Findings of the Association for Computational Linguistics: NAACL', "conference", 3, "S4363605604", None, None),
    ("findings_emnlp", "Findings of EMNLP", 'Findings of the Association for Computational Linguistics: EMNLP', "conference", 3, "S7407096085", None, None),
    ("tacl", "TACL", "Transactions of the Association for Computational Linguistics", "journal", 1, "S2729999759", None, None),
    ("computational_linguistics", "Computational Linguistics", "Computational Linguistics", "journal", 1, "S155526855", None, None),
    ("jair", "JAIR", "Journal of Artificial Intelligence Research", "journal", 2, "S139930977", None, None),
    ("sigir", "SIGIR", "ACM SIGIR Conference on Research and Development in Information Retrieval", "conference", 1, "", None, None),
    ("wsdm", "WSDM", "ACM International Conference on Web Search and Data Mining", "conference", 2, "S4363608885", None, None),
    ("cikm", "CIKM", "ACM International Conference on Information and Knowledge Management", "conference", 2, "S4393918199", None, None),
    ("ecir", "ECIR", "European Conference on Information Retrieval", "conference", 2, "", None, None),
    ("ictir", "ICTIR", "International Conference on the Theory of Information Retrieval", "conference", 2, "", None, None),
    ("www", "WWW", "International World Wide Web Conference", "conference", 1, "S7407088480", None, None),
    ("clef", "CLEF", "Conference and Labs of the Evaluation Forum", "conference", 3, "", None, None),
    ("tois", "ACM TOIS", "ACM Transactions on Information Systems", "journal", 2, "", None, None),
    ("ipm", "IP&M", "Information Processing and Management", "journal", 2, "", None, None),

    # --- vision / multimedia / documents ---
    ("cvpr", "CVPR", "IEEE/CVF Conference on Computer Vision and Pattern Recognition", "conference", 1, "", None, None),
    ("iccv", "ICCV", "IEEE/CVF International Conference on Computer Vision", "conference", 1, "", None, None),
    ("eccv", "ECCV", "European Conference on Computer Vision", "conference", 1, "", None, None),
    ("wacv", "WACV", "IEEE/CVF Winter Conference on Applications of Computer Vision", "conference", 2, "", None, None),
    ("bmvc", "BMVC", "British Machine Vision Conference", "conference", 2, "", None, None),
    ("accv", "ACCV", "Asian Conference on Computer Vision", "conference", 2, "", None, None),
    ("threedv", "3DV", "International Conference on 3D Vision", "conference", 2, "", None, None),
    ("icpr", "ICPR", "International Conference on Pattern Recognition", "conference", 2, "", None, None),
    ("icip", "ICIP", "IEEE International Conference on Image Processing", "conference", 2, "", None, None),
    ("acmmm", "ACM Multimedia", "ACM International Conference on Multimedia", "conference", 1, "", None, None),
    ("icme", "ICME", "IEEE International Conference on Multimedia and Expo", "conference", 2, "", None, None),
    ("icdar", "ICDAR", "International Conference on Document Analysis and Recognition", "conference", 2, "", None, None),
    ("das", "DAS", "International Workshop on Document Analysis Systems", "workshop", 3, "", None, None),
    ("doceng", "DocEng", "ACM Symposium on Document Engineering", "conference", 3, "", None, None),
    ("tpami", "IEEE TPAMI", "IEEE Transactions on Pattern Analysis and Machine Intelligence", "journal", 1, "", None, None),
    ("ijcv", "IJCV", "International Journal of Computer Vision", "journal", 2, "", None, None),

    # --- medical AI / health ---
    ("miccai", "MICCAI", "Medical Image Computing and Computer Assisted Intervention", "conference", 1, "", None, None),
    ("midl", "MIDL", "Medical Imaging with Deep Learning", "conference", 1, "", None, None),
    ("ml4h", "ML4H", "Machine Learning for Health", "workshop", 3, "", None, None),
    ("chil", "CHIL", "ACM Conference on Health, Inference, and Learning", "conference", 2, "", None, None),
    ("isbi", "ISBI", "IEEE International Symposium on Biomedical Imaging", "conference", 2, "", None, None),
    ("ieee_bhi", "IEEE BHI", "IEEE-EMBS International Conference on Biomedical and Health Informatics", "conference", 2, "", None, None),
    ("ieee_embc", "IEEE EMBC", "IEEE Engineering in Medicine and Biology Conference", "conference", 2, "", None, None),
    ("amia", "AMIA", "AMIA Annual Symposium", "conference", 2, "", None, None),
    ("spie_mi", "SPIE Medical Imaging", "SPIE Medical Imaging", "conference", 2, "", None, None),
    ("medinfo", "MedInfo", "World Congress on Medical and Health Informatics", "conference", 3, "", None, None),
    ("media", "Medical Image Analysis", "Medical Image Analysis", "journal", 1, "", None, None),
    ("tmi", "IEEE TMI", "IEEE Transactions on Medical Imaging", "journal", 1, "", None, None),
    ("npj_digital_medicine", "npj Digital Medicine", "npj Digital Medicine", "journal", 1, "", None, None),

    # --- bioinformatics / computational biology ---
    ("ismb", "ISMB", "Intelligent Systems for Molecular Biology", "conference", 1, "", None, None),
    ("recomb", "RECOMB", "Research in Computational Molecular Biology", "conference", 1, "", None, None),
    ("eccb", "ECCB", "European Conference on Computational Biology", "conference", 2, "", None, None),
    ("psb", "PSB", "Pacific Symposium on Biocomputing", "conference", 2, "", None, None),
    ("bibm", "IEEE BIBM", "IEEE International Conference on Bioinformatics and Biomedicine", "conference", 2, "", None, None),
    ("acm_bcb", "ACM-BCB", "ACM Conference on Bioinformatics, Computational Biology, and Health Informatics", "conference", 2, "", None, None),
    ("apbc", "APBC", "Asia Pacific Bioinformatics Conference", "conference", 3, "", None, None),
    ("giw", "GIW", "Genome Informatics Workshop", "workshop", 3, "", None, None),
    ("isbra", "ISBRA", "International Symposium on Bioinformatics Research and Applications", "conference", 3, "", None, None),
    ("mlcb", "MLCB", "Machine Learning in Computational Biology", "workshop", 3, "", None, None),
    ("hicomb", "HiCOMB", "Workshop on High Performance Computational Biology", "workshop", 3, "", None, None),
    ("netbio", "NetBio", "Network Biology workshop", "workshop", 3, "", None, None),
    ("bioinformatics", "Bioinformatics", "Bioinformatics", "journal", 1, "", None, None),
    ("plos_comp_bio", "PLOS Comp Biol", "PLOS Computational Biology", "journal", 1, "", None, None),
    ("bib", "Briefings in Bioinformatics", "Briefings in Bioinformatics", "journal", 2, "", None, None),

    # --- drug discovery / molecular ---
    ("jcim", "JCIM", "Journal of Chemical Information and Modeling", "journal", 2, "", None, None),
    ("npj_comp_mater", "npj Comput Mater", "npj Computational Materials", "journal", 2, "", None, None),

    # --- neuroscience ---
    ("cosyne", "COSYNE", "Computational and Systems Neuroscience", "conference", 2, "", None, None),
    ("ccn", "CCN", "Cognitive Computational Neuroscience", "conference", 2, "", None, None),
    ("cns", "CNS", "Computational Neuroscience Meeting", "conference", 3, "", None, None),
    ("bernstein", "Bernstein Conference", "Bernstein Conference", "conference", 3, "", None, None),
    ("sfn", "SfN", "Society for Neuroscience", "conference", 2, "", None, None),
    ("j_comput_neurosci", "J Comput Neurosci", "Journal of Computational Neuroscience", "journal", 2, "", None, None),
    ("neural_computation", "Neural Computation", "Neural Computation", "journal", 2, "", None, None),

    # --- scientific ML / dynamics / HPC ---
    ("l4dc", "L4DC", "Learning for Dynamics and Control", "conference", 1, "", None, None),
    ("siam_cse", "SIAM CSE", "SIAM Conference on Computational Science and Engineering", "conference", 2, "", None, None),
    ("siam_uq", "SIAM UQ", "SIAM Conference on Uncertainty Quantification", "conference", 2, "", None, None),
    ("siam_ds", "SIAM DS", "SIAM Conference on Applications of Dynamical Systems", "conference", 2, "", None, None),
    ("siam_opt", "SIAM OPT", "SIAM Conference on Optimization", "conference", 2, "", None, None),
    ("sc", "SC", "International Conference for High Performance Computing, Networking, Storage, and Analysis", "conference", 2, "", None, None),
    ("isc", "ISC", "ISC High Performance", "conference", 3, "", None, None),
    ("siam_sisc", "SIAM J Sci Comput", "SIAM Journal on Scientific Computing", "journal", 1, "", None, None),
    ("jcp", "J Comput Phys", "Journal of Computational Physics", "journal", 1, "", None, None),

    # --- data mining / databases / recommender ---
    ("kdd", "KDD", "ACM SIGKDD Conference on Knowledge Discovery and Data Mining", "conference", 1, "S4363608767", None, None),
    ("icdm", "ICDM", "IEEE International Conference on Data Mining", "conference", 2, "S4210214883", None, None),
    ("sdm", "SDM", "SIAM International Conference on Data Mining", "conference", 2, "", ["SIAM International Conference on Data Mining"], None),
    ("ecml_pkdd", "ECML-PKDD", "Machine Learning and Knowledge Discovery in Databases", "conference", 2, "", None, None),
    ("pakdd", "PAKDD", "Pacific-Asia Conference on Knowledge Discovery and Data Mining", "conference", 2, "", None, None),
    ("recsys", "RecSys", "ACM Conference on Recommender Systems", "conference", 1, "", None, None),
    ("asonam", "ASONAM", "International Conference on Advances in Social Networks Analysis and Mining", "conference", 3, "", None, None),
    ("vldb", "PVLDB", "Proceedings of the VLDB Endowment", "journal", 1, "S4210226185", None, None),
    ("sigmod", "SIGMOD", "ACM SIGMOD International Conference on Management of Data", "conference", 1, "S4393915683", None, None),
    ("icde", "ICDE", "IEEE International Conference on Data Engineering", "conference", 1, "", None, None),
    ("edbt", "EDBT", "International Conference on Extending Database Technology", "conference", 2, "", None, None),
    ("vldb_journal", "VLDB Journal", "The VLDB Journal", "journal", 1, "S78926909", None, None),
    ("tkde", "IEEE TKDE", "IEEE Transactions on Knowledge and Data Engineering", "journal", 1, "S30698027", None, None),
    ("tkdd", "ACM TKDD", "ACM Transactions on Knowledge Discovery from Data", "journal", 2, "S41523882", None, None),
    ("dmkd", "DMKD", "Data Mining and Knowledge Discovery", "journal", 2, "S121920818", None, None),
    ("ml_journal", "Machine Learning", "Machine Learning", "journal", 1, "S62148650", None, None),
    ("pattern_recognition", "Pattern Recognition", "Pattern Recognition", "journal", 2, "S414566", None, None),
    ("neural_networks", "Neural Networks", "Neural Networks", "journal", 2, "S123019304", None, None),

    # --- robotics / embodied ---
    ("icra", "ICRA", "IEEE International Conference on Robotics and Automation", "conference", 1, "", None, None),
    ("iros", "IROS", "IEEE/RSJ International Conference on Intelligent Robots and Systems", "conference", 1, "", None, None),
    ("rss", "RSS", "Robotics: Science and Systems", "conference", 1, "", None, None),
    ("corl", "CoRL", "Conference on Robot Learning", "conference", 1, "", None, None),
    ("hri", "HRI", "ACM/IEEE International Conference on Human-Robot Interaction", "conference", 2, "", None, None),
    ("aamas", "AAMAS", "International Conference on Autonomous Agents and Multiagent Systems", "conference", 2, "", None, None),
    ("icaps", "ICAPS", "International Conference on Automated Planning and Scheduling", "conference", 2, "", None, None),
    ("case", "CASE", "IEEE International Conference on Automation Science and Engineering", "conference", 2, "", None, None),
    ("humanoids", "Humanoids", "IEEE-RAS International Conference on Humanoid Robots", "conference", 2, "", None, None),
    ("t_ro", "IEEE T-RO", "IEEE Transactions on Robotics", "journal", 1, "", None, None),
    ("ra_l", "IEEE RA-L", "IEEE Robotics and Automation Letters", "journal", 2, "", None, None),

    # --- speech / audio ---
    ("interspeech", "Interspeech", "Interspeech", "conference", 1, "", None, None),
    ("icassp", "ICASSP", "IEEE International Conference on Acoustics, Speech and Signal Processing", "conference", 1, "", None, None),
    ("asru", "ASRU", "IEEE Automatic Speech Recognition and Understanding Workshop", "workshop", 2, "", None, None),
    ("slt", "SLT", "IEEE Spoken Language Technology Workshop", "workshop", 2, "", None, None),
    ("ismir", "ISMIR", "International Society for Music Information Retrieval Conference", "conference", 2, "", None, None),
    ("dcase", "DCASE", "Detection and Classification of Acoustic Scenes and Events", "workshop", 2, "", None, None),
    ("eusipco", "EUSIPCO", "European Signal Processing Conference", "conference", 2, "", None, None),
    ("t_signal_processing", "IEEE TSP", "IEEE Transactions on Signal Processing", "journal", 1, "", None, None),

    # --- geospatial / climate ---
    ("igarss", "IGARSS", "IEEE International Geoscience and Remote Sensing Symposium", "conference", 2, "", None, None),
    ("isprs_congress", "ISPRS Congress", "ISPRS Congress", "conference", 2, "", None, None),
    ("sigspatial", "SIGSPATIAL", "ACM SIGSPATIAL International Conference on Advances in Geographic Information Systems", "conference", 2, "", None, None),
    ("agu", "AGU", "AGU Fall Meeting", "conference", 2, "", None, None),
    ("egu", "EGU", "EGU General Assembly", "conference", 2, "", None, None),
    ("ams", "AMS", "AMS Annual Meeting", "conference", 2, "", None, None),
    ("tgrs", "IEEE TGRS", "IEEE Transactions on Geoscience and Remote Sensing", "journal", 1, "", None, None),
    ("isprs_j", "ISPRS J", "ISPRS Journal of Photogrammetry and Remote Sensing", "journal", 1, "", None, None),

    # --- software engineering / PL ---
    ("icse", "ICSE", "International Conference on Software Engineering", "conference", 1, "", None, None),
    ("fse", "FSE", "ACM International Conference on the Foundations of Software Engineering", "conference", 1, "", None, None),
    ("ase", "ASE", "IEEE/ACM International Conference on Automated Software Engineering", "conference", 1, "", None, None),
    ("issta", "ISSTA", "ACM SIGSOFT International Symposium on Software Testing and Analysis", "conference", 1, "", None, None),
    ("msr", "MSR", "International Conference on Mining Software Repositories", "conference", 2, "", None, None),
    ("saner", "SANER", "IEEE International Conference on Software Analysis, Evolution and Reengineering", "conference", 2, "", None, None),
    ("ipc", "ICPC", "IEEE/ACM International Conference on Program Comprehension", "conference", 2, "", None, None),
    ("pldi", "PLDI", "ACM SIGPLAN Conference on Programming Language Design and Implementation", "conference", 1, "", None, None),
    ("popl", "POPL", "ACM SIGPLAN Symposium on Principles of Programming Languages", "conference", 1, "", None, None),
    ("oopsla", "OOPSLA", "ACM SIGPLAN Conference on Object-Oriented Programming, Systems, Languages, and Applications", "conference", 1, "", None, None),
    ("cav", "CAV", "International Conference on Computer Aided Verification", "conference", 1, "", None, None),
    ("tse", "IEEE TSE", "IEEE Transactions on Software Engineering", "journal", 1, "", None, None),
    ("tosem", "ACM TOSEM", "ACM Transactions on Software Engineering and Methodology", "journal", 1, "", None, None),

    # --- ML systems / architecture ---
    ("mlsys", "MLSys", "Conference on Machine Learning and Systems", "conference", 1, "", None, None),
    ("euromlsys", "EuroMLSys", "European Conference on Machine Learning and Systems", "workshop", 3, "", None, None),
    ("osdi", "OSDI", "USENIX Symposium on Operating Systems Design and Implementation", "conference", 1, "", None, None),
    ("sosp", "SOSP", "ACM Symposium on Operating Systems Principles", "conference", 1, "", None, None),
    ("eurosys", "EuroSys", "European Conference on Computer Systems", "conference", 1, "", None, None),
    ("atc", "USENIX ATC", "USENIX Annual Technical Conference", "conference", 1, "", None, None),
    ("asplos", "ASPLOS", "ACM International Conference on Architectural Support for Programming Languages and Operating Systems", "conference", 1, "", None, None),
    ("isca", "ISCA", "ACM/IEEE International Symposium on Computer Architecture", "conference", 1, "", None, None),
    ("micro", "MICRO", "IEEE/ACM International Symposium on Microarchitecture", "conference", 1, "", None, None),
    ("hpca", "HPCA", "IEEE International Symposium on High-Performance Computer Architecture", "conference", 1, "", None, None),

    # --- security / privacy / trustworthy AI ---
    ("ieee_sp", "IEEE S&P", "IEEE Symposium on Security and Privacy", "conference", 1, "S4210233669", None, None),
    ("usenix_security", "USENIX Security", "USENIX Security Symposium", "conference", 1, "S4306421123", None, None),
    ("ccs", "CCS", "ACM SIGSAC Conference on Computer and Communications Security", "conference", 1, "S4393917527", None, None),
    ("ndss", "NDSS", "Network and Distributed System Security Symposium", "conference", 1, "S4306420590", None, None),
    ("satml", "SaTML", "IEEE Conference on Secure and Trustworthy Machine Learning", "conference", 2, "S7407087861", None, None),
    ("pets", "PETS", "Privacy Enhancing Technologies Symposium", "conference", 2, "", None, None),
    ("esorics", "ESORICS", "European Symposium on Research in Computer Security", "conference", 2, "", None, None),
    ("asiaccs", "ASIACCS", "ACM Asia Conference on Computer and Communications Security", "conference", 2, "", None, None),
    ("raid", "RAID", "International Symposium on Research in Attacks, Intrusions and Defenses", "conference", 2, "", None, None),
    ("aies", "AIES", "AAAI/ACM Conference on AI, Ethics, and Society", "conference", 2, "", None, None),
    ("tdsc", "IEEE TDSC", "IEEE Transactions on Dependable and Secure Computing", "journal", 2, "", None, None),
    ("tops", "ACM TOPS", "ACM Transactions on Privacy and Security", "journal", 2, "", None, None),

    # --- HCI / education ---
    ("chi", "CHI", "ACM Conference on Human Factors in Computing Systems", "conference", 1, "", None, None),
    ("uist", "UIST", "ACM Symposium on User Interface Software and Technology", "conference", 1, "", None, None),
    ("cscw", "CSCW", "ACM Conference on Computer-Supported Cooperative Work and Social Computing", "conference", 1, "", None, None),
    ("iui", "IUI", "ACM International Conference on Intelligent User Interfaces", "conference", 2, "", None, None),
    ("dis", "DIS", "ACM Designing Interactive Systems Conference", "conference", 2, "", None, None),
    ("assets", "ASSETS", "ACM SIGACCESS Conference on Computers and Accessibility", "conference", 2, "", None, None),
    ("aied", "AIED", "International Conference on Artificial Intelligence in Education", "conference", 2, "", None, None),
    ("edm", "EDM", "International Conference on Educational Data Mining", "conference", 2, "", None, None),
    ("lak", "LAK", "International Conference on Learning Analytics and Knowledge", "conference", 2, "", None, None),

    # --- finance / decision ---
    ("icaif", "ICAIF", "ACM International Conference on AI in Finance", "conference", 2, "", None, None),
    ("acm_ec", "ACM EC", "ACM Conference on Economics and Computation", "conference", 1, "", None, None),

    # --- misc journals ---
    ("jmlr", "JMLR", "Journal of Machine Learning Research", "journal", 1, "S118988714", None, None),
    ("tnnls", "IEEE TNNLS", "IEEE Transactions on Neural Networks and Learning Systems", "journal", 2, "S4210175523", None, None),
    ("scientific_data", "Scientific Data", "Scientific Data", "journal", 2, "S2607323502", None, None),

    # --- workshops ---
    ("blackboxnlp", "BlackboxNLP", "BlackboxNLP Workshop on Analyzing and Interpreting Neural Networks", "workshop", 3, "S7407088969", None, None),
]

# ---------------------------------------------------------------------------
# 24 research domains from Part I, weighted from Part IV.
# ---------------------------------------------------------------------------

D = [
    ("LLM Evaluation and Reliability", 20,
     ["large language model evaluation", "benchmark contamination", "llm reasoning evaluation"],
     "benchmark;evaluation;contamination;reasoning;calibration;uncertainty;hallucination;factuality;robustness;generalization;out-of-distribution;llm-as-a-judge;long-context;multilingual",
     ["neurips","icml","iclr","aaai","ijcai","aistats","uai","acl","emnlp","naacl","eacl","coling","conll",
      "findings_acl","findings_naacl","findings_emnlp","tacl","aacl","computational_linguistics","jair","blackboxnlp"]),

    ("RAG and Retrieval", 18,
     ["retrieval augmented generation", "dense retrieval", "information retrieval evaluation"],
     "retrieval;rag;reranking;embedding;index;query;multi-hop;citation;attribution;grounding;knowledge base;document",
     ["sigir","wsdm","cikm","kdd","www","ecir","ictir","clef","acl","emnlp","naacl","neurips","iclr","aaai","ijcai","tois","ipm"]),

    ("Agents and Tool Use", 18,
     ["language model agent", "tool use", "agent planning"],
     "agent;tool use;tool calling;planning;multi-agent;function calling;browser;computer use;self-correction;memory;orchestration;workflow",
     ["neurips","icml","iclr","aaai","ijcai","aamas","acl","emnlp","sigdial","icaps","corl","rss","icra","iros"]),

    ("Data-Centric AI", 15,
     ["data quality machine learning", "label noise", "dataset curation"],
     "label noise;annotation;data selection;deduplication;data quality;synthetic data;active learning;curriculum;long-tail;imbalance;distribution shift;contamination;provenance",
     ["neurips","icml","iclr","kdd","aaai","ijcai","ecml_pkdd","icdm","sdm","aistats","tkde","tkdd","dmkd","jmlr","icde","edbt","pakdd","sigmod","vldb","vldb_journal","scientific_data"]),

    ("Efficient Inference and ML Systems", 12,
     ["efficient inference", "quantization", "model compression"],
     "quantization;pruning;distillation;speculative decoding;kv cache;attention efficiency;mixture of experts;routing;batching;serving;on-device;latency;throughput;memory",
     ["mlsys","neurips","icml","iclr","osdi","sosp","eurosys","atc","asplos","isca","micro","hpca","sc","euromlsys"]),

    ("Multimodal and Document AI", 12,
     ["multimodal large language model", "document understanding", "vision language"],
     "multimodal;vision-language;document;ocr;layout;table;chart;diagram;video understanding;visual question answering;grounding;alignment;modality",
     ["cvpr","iccv","eccv","wacv","bmvc","accv","threedv","icpr","tpami","ijcv","acl","emnlp","neurips","iclr","acmmm","icme","icip","icdar","das","doceng","interspeech","icassp"]),

    ("Medical AI and Healthcare", 15,
     ["medical image analysis", "clinical machine learning", "healthcare ai"],
     "medical imaging;clinical;patient;diagnosis;segmentation;radiology;pathology;retinal;fundus;eeg;ecg;electronic health record;prognosis;calibration;federated;hospital",
     ["miccai","midl","ml4h","chil","isbi","ieee_bhi","ieee_embc","amia","spie_mi","medinfo","media","tmi","npj_digital_medicine","neurips","icml","iclr","scientific_data"]),

    ("Bioinformatics and Computational Biology", 17,
     ["computational biology", "genomics", "single-cell analysis"],
     "genomics;transcriptomics;single-cell;rna-seq;variant;epigenomics;protein;gene expression;multi-omics;microbiome;sequence model;batch correction",
     ["ismb","recomb","eccb","psb","bibm","acm_bcb","apbc","giw","isbra","mlcb","hicomb","netbio","bioinformatics","plos_comp_bio","bib","neurips","icml","iclr"]),

    ("Drug Discovery and Molecular ML", 10,
     ["molecular property prediction", "drug discovery", "protein ligand"],
     "molecule;molecular;drug;ligand;binding affinity;admet;toxicity;scaffold;retrosynthesis;docking;virtual screening;materials",
     ["ismb","recomb","psb","bibm","acm_bcb","jcim","npj_comp_mater","neurips","icml","iclr"]),

    ("Neuroscience and Neural Data", 12,
     ["neural decoding", "computational neuroscience", "eeg decoding"],
     "neural encoding;decoding;spike;neural population;brain-computer interface;eeg;meg;fmri;connectome;neuroscience;spiking",
     ["cosyne","ccn","cns","bernstein","sfn","neurips","icml","iclr","miccai","isbi","j_comput_neurosci","neural_computation"]),

    ("Scientific ML and Dynamical Systems", 17,
     ["physics informed neural network", "neural operator", "dynamical system learning"],
     "dynamical system;system identification;ode;pde;physics-informed;neural operator;surrogate;inverse problem;data assimilation;simulation;conservation;uncertainty quantification",
     ["l4dc","siam_cse","siam_uq","siam_ds","siam_opt","neurips","icml","iclr","aistats","uai","siam_sisc","jcp","sc","isc"]),
    ("Time Series and Forecasting", 12,
     ["time series forecasting", "anomaly detection time series", "tabular data"],
     "time series;forecasting;temporal;anomaly detection;change point;irregular sampling;imputation;spatiotemporal;tabular;seasonal;autoregressive;regime",
     ["kdd","icdm","sdm","aistats","neurips","icml","iclr","eusipco","t_signal_processing","tnnls","ml_journal","jmlr","pattern_recognition","neural_networks","tkde"]),

    ("Remote Sensing and Geospatial AI", 7,
     ["remote sensing", "satellite imagery", "land cover classification"],
     "remote sensing;satellite;aerial;land cover;crop;hyperspectral;multispectral;geospatial;change detection;deforestation;flood;wildfire;gis",
     ["igarss","isprs_congress","sigspatial","cvpr","iccv","eccv","kdd","tgrs","isprs_j"]),

    ("Climate and Environmental ML", 5,
     ["climate machine learning", "weather forecasting", "environmental modeling"],
     "climate;weather;precipitation;nowcasting;downscaling;air quality;hydrology;ocean;ecosystem;renewable energy;earth system",
     ["agu","egu","ams","igarss","siam_cse","neurips","icml"]),

    ("Industrial AI and Engineering", 5,
     ["predictive maintenance", "industrial anomaly detection", "fault detection"],
     "predictive maintenance;fault detection;remaining useful life;industrial;inspection;sensor;manufacturing;digital twin;structural health;nondestructive;semiconductor",
     ["kdd","icdm","icra","iros","case","neurips","icml","tnnls"]),

    ("Graph ML and Network Science", 4,
     ["graph neural network", "graph representation learning", "knowledge graph"],
     "graph neural;gnn;node classification;link prediction;heterogeneous graph;temporal graph;graph transformer;graph generation;knowledge graph;graph anomaly",
     ["neurips","icml","iclr","kdd","www","wsdm","sdm","icdm","asonam","jmlr"]),

    ("Recommender Systems", 3,
     ["recommender system", "collaborative filtering", "sequential recommendation"],
     "recommendation;recommender;collaborative filtering;cold-start;ranking;personalization;popularity bias;sequential recommendation;user modeling",
     ["recsys","sigir","wsdm","kdd","www","cikm","ecir"]),

    ("Speech and Audio ML", 3,
     ["speech recognition", "speech synthesis", "audio language model"],
     "speech;asr;tts;speaker;diarization;audio;acoustic;music;source separation;paralinguistic;whisper;enhancement",
     ["interspeech","icassp","asru","slt","ismir","dcase","acmmm","eusipco","t_signal_processing"]),

    ("Robotics and Embodied AI", 3,
     ["robot learning", "manipulation", "embodied ai"],
     "robot;manipulation;grasping;navigation;planning;imitation learning;sim-to-real;embodied;autonomous;vision-language-action",
     ["icra","iros","rss","corl","hri","aamas","icaps","case","humanoids","t_ro","ra_l"]),

    ("Software Engineering AI", 3,
     ["code generation", "program repair", "software engineering agent"],
     "code generation;code completion;program repair;bug;test generation;code review;vulnerability detection;repository;agent;static analysis;verification",
     ["icse","fse","ase","issta","msr","saner","ipc","pldi","popl","oopsla","cav","tse","tosem"]),

    ("AI Security and Trustworthy AI", 4,
     ["adversarial machine learning", "prompt injection", "privacy machine learning"],
     "adversarial;poisoning;backdoor;model extraction;membership inference;differential privacy;federated;prompt injection;fairness;bias;explainability;watermark;provenance",
     ["ieee_sp","usenix_security","ccs","ndss","satml","pets","esorics","asiaccs","raid","aies","neurips","icml","iclr","tdsc","tops"]),

    ("Human-AI Interaction", 2,
     ["human-ai collaboration", "trust in ai", "human evaluation of ai"],
     "human-ai;human-agent;trust;reliance;explanation;decision support;human evaluation;interactive;user study;oversight;delegation",
     ["chi","uist","cscw","iui","dis","assets","hri","aies"]),

    ("Financial and Decision ML", 2,
     ["financial machine learning", "risk prediction", "causal inference"],
     "financial;market;risk;fraud;credit;portfolio;causal inference;treatment effect;decision;backtesting;econometrics",
     ["icaif","acm_ec","kdd","wsdm","neurips","icml","aistats"]),

    ("AI for Education and Science", 2,
     ["intelligent tutoring system", "automated assessment", "ai for science"],
     "education;tutoring;assessment;feedback;learning analytics;student;theorem proving;formal reasoning;astronomy;chemistry;ecology;archaeology",
     ["aied","edm","lak","aaai","ijcai","neurips","icml"]),
]

# ---------------------------------------------------------------------------

KEYS = {v[0] for v in V}
for name, _w, _q, _k, venues in D:
    missing = [x for x in venues if x not in KEYS]
    assert not missing, f"domain {name!r} references unknown venues: {missing}"

used = {x for _n, _w, _q, _k, vs in D for x in vs}
unused = sorted(KEYS - used)
if unused:
    print("dropping venues no domain references:", unused)
    V = [v for v in V if v[0] in used]


def emit_venues():
    out = [
        "# Venue allowlist, generated from complete_research_domain_master_list.md",
        "# (Part II conferences, Part III journals). Regenerate with tools/build_config.py.",
        "#",
        "#   kind: conference | journal | workshop",
        "#   tier: 1 = flagship, 2 = strong/specialized, 3 = lower bar / workshop",
        "#   openalex: verified OpenAlex source id",
        "#   openalex_search: no id yet; resolved once by exact name, cached in data/venue_ids.json",
        "#   s2: Semantic Scholar venue string for venues OpenAlex cannot see (OpenReview, PMLR, SIAM)",
        "",
        "venues:",
    ]
    for key, label, full, kind, tier, oa, s2, search in V:
        out.append(f"  {key}:")
        out.append(f"    label: {label!r}")
        out.append(f"    full: {full!r}")
        out.append(f"    kind: {kind}")
        out.append(f"    tier: {tier}")
        if oa:
            out.append(f"    openalex: {oa}")
        elif s2:
            out.append("    s2:")
            for alias in s2:
                out.append(f"      - {alias!r}")
        else:
            out.append(f"    openalex_search: {full!r}")
        out.append("")
    return "\n".join(out)


def emit_users():
    out = [
        "# Generated from complete_research_domain_master_list.md (Parts I, IV).",
        "# Regenerate with tools/build_config.py.",
        "#",
        "# `weight` is the monitoring weight from Part IV, normalised at runtime.",
        "# A domain is chosen by largest deficit against its target share, so the",
        "# long-run split follows these numbers without a fixed cycle.",
        "",
        "users:",
        "  - name: Danish",
        "    email: danishansari27032005@gmail.com",
        "    # Passed to the LLM so the build-this section is aimed at applied work.",
        "    focus: >",
        "      Undergraduate CS student. Builds applied systems rather than theory:",
        "      datasets, benchmarks, evaluations, and applications of existing methods",
        "      to new problems.",
        "    domains:",
    ]
    for name, weight, queries, keywords, venues in D:
        out.append(f"      - name: {name!r}")
        out.append(f"        weight: {weight}")
        out.append("        queries:")
        for q in queries:
            out.append(f"          - {q!r}")
        out.append("        venues:")
        for v in venues:
            out.append(f"          - {v}")
        out.append("        keywords:")
        for k in keywords.split(";"):
            out.append(f"          - {k!r}")
        out.append("")
    return "\n".join(out)


import sys

if "--force" not in sys.argv:
    sys.exit(
        "config/venues.yaml is hand-curated now, and this generator would overwrite it\n"
        "with the older 192-venue list. Pass --force only if you really mean to replace it."
    )

open("config/venues.yaml", "w", encoding="utf-8").write(emit_venues())
open("config/users.yaml", "w", encoding="utf-8").write(emit_users())

print(f"wrote {len(V)} venues and {len(D)} domains")
print("total weight:", sum(d[1] for d in D))
