# B.S.E. Computer Engineering — Course & Prerequisite Flowcharts

Generated offline from persisted UMich `UMScheduleOfClasses` offerings and CoE Bulletin prerequisites.

- **Solid arrows (`-->`)**: Enforced prerequisites
- **Dashed arrows (`-.->`)**: Advisory prerequisites
- **`co-req` label**: Preceded or accompanied by (co-requisite)
- **`OR` hexagons**: Choose any incoming branch
- **`★ MDE`**: Approved Computer Engineering Major Design Experience capstone

## B.S.E. Computer Engineering — Full Course & Prerequisite Flowchart

```mermaid
%% B.S.E. Computer Engineering — Full Course & Prerequisite Flowchart
flowchart TD
    subgraph coe_core["College of Engineering Core (Math, Science, Intro Engr)"]
        CHEM_125["<b>CHEM 125</b><br/>General Chemistry Lab I<br/>1 cr · FA26 · WN27"]:::coeCore
        CHEM_126["<b>CHEM 126</b><br/>General Chemistry Lab II<br/>1 cr · FA26 · WN27"]:::coeCore
        CHEM_130["<b>CHEM 130</b><br/>General Chemistry<br/>3 cr · FA26 · WN27"]:::coeCore
        ENGR_100["<b>ENGR 100</b><br/>Introduction to Engineering<br/>4 cr · FA26 · WN27"]:::coeCore
        ENGR_101["<b>ENGR 101</b><br/>Introduction to Computers and Pro…<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_115["<b>MATH 115</b><br/>Calculus I<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_116["<b>MATH 116</b><br/>Calculus II<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_215["<b>MATH 215</b><br/>Calculus III<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_216["<b>MATH 216</b><br/>Intro to Differential Equations<br/>4 cr · FA26 · WN27"]:::coeCore
        PHYSICS_140["<b>PHYSICS 140</b><br/>General Physics I<br/>4 cr · FA26 · WN27"]:::coeCore
        PHYSICS_141["<b>PHYSICS 141</b><br/>Elementary Laboratory I<br/>1 cr · FA26 · WN27"]:::coeCore
        PHYSICS_240["<b>PHYSICS 240</b><br/>General Physics II<br/>4 cr · FA26 · WN27"]:::coeCore
        PHYSICS_241["<b>PHYSICS 241</b><br/>Elementary Laboratory II<br/>1 cr · FA26 · WN27"]:::coeCore
    end
    subgraph ce_core["CE Program Core (32 cr)"]
        EECS_203["<b>EECS 203</b><br/>Discrete Mathematics<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_215["<b>EECS 215</b><br/>Introduction to Electronic Circui…<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_216["<b>EECS 216</b><br/>Introduction to Signals and Syste…<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_270["<b>EECS 270</b><br/>Introduction to Logic Design<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_280["<b>EECS 280</b><br/>Programming and Introductory Data…<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_301["<b>EECS 301</b><br/>Probabilistic Methods in Engineer…<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_370["<b>EECS 370</b><br/>Introduction to Computer Organiza…<br/>4 cr · FA26 · WN27"]:::ceCore
        MATH_425["<b>MATH 425</b><br/>Introduction to Probability<br/>3 cr · FA26 · WN27"]:::ceCore
        STATS_412["<b>STATS 412</b><br/>Intro to Probability & Statistics<br/>3 cr · FA26 · WN27"]:::ceCore
        TCHNCLCM_300["<b>TCHNCLCM 300</b><br/>Technical Communication for Elect…<br/>1 cr · FA26 · WN27"]:::ceCore
    end
    subgraph core_electives["CE Core Electives (Choose 2 / 8 cr)"]
        EECS_281["<b>EECS 281</b><br/>Data Structures and Algorithms<br/>4 cr · FA26 · WN27"]:::coreElective
        EECS_312["<b>EECS 312</b><br/>Digital Integrated Circuits<br/>4 cr · FA26 · WN27"]:::coreElective
        EECS_351["<b>EECS 351</b><br/>Introduction to Digital Signal Pr…<br/>4 cr · FA26 · WN27"]:::coreElective
        EECS_373["<b>EECS 373</b><br/>Introduction to Embedded System D…<br/>4 cr · FA26 · WN27"]:::coreElective
    end
    subgraph upper_ce["Upper-Level CE Electives (10 cr total incl. MDE)"]
        ECE_549["<b>ECE 549</b><br/>Introduction to Quantum Computati…<br/>3 cr"]:::upperCe
        EECS_320["<b>EECS 320</b><br/>Introduction to Semiconductor Dev…<br/>4 cr · FA26 · WN27"]:::upperCe
        EECS_428["<b>EECS 428</b><br/>Introduction to Quantum Nanotechn…<br/>3 cr · FA26"]:::upperCe
        EECS_442["<b>EECS 442</b><br/>Computer Vision<br/>4 cr · FA26 · WN27"]:::upperCe
        EECS_461["<b>EECS 461</b><br/>Embedded Control Systems<br/>4 cr · FA26 · WN27"]:::upperCe
        EECS_471["<b>EECS 471</b><br/>Applied Parallel Programming with…<br/>4 cr · FA26 · WN27"]:::upperCe
        EECS_475["<b>EECS 475</b><br/>Introduction to Cryptography<br/>4 cr · FA26"]:::upperCe
        EECS_476["<b>EECS 476</b><br/>Data Mining<br/>4 cr"]:::upperCe
        EECS_478["<b>EECS 478</b><br/>Logic Circuit Synthesis and Optim…<br/>4 cr · WN27"]:::upperCe
        EECS_479["<b>EECS 479</b><br/>Introduction to Quantum Computing<br/>4 cr · FA26 · WN27"]:::upperCe
        EECS_482["<b>EECS 482</b><br/>Introduction to Operating Systems<br/>4 cr · FA26 · WN27"]:::upperCe
        EECS_483["<b>EECS 483</b><br/>Compiler Construction<br/>4 cr · WN27"]:::upperCe
        EECS_484["<b>EECS 484</b><br/>Database Management Systems<br/>4 cr · FA26 · WN27"]:::upperCe
        EECS_485["<b>EECS 485</b><br/>Web Systems<br/>4 cr · FA26 · WN27"]:::upperCe
        EECS_489["<b>EECS 489</b><br/>Computer Networks<br/>4 cr · FA26 · WN27"]:::upperCe
        EECS_492["<b>EECS 492</b><br/>Introduction to Artificial Intell…<br/>4 cr · FA26 · WN27"]:::upperCe
    end
    subgraph senior_design["Senior Design / Major Design Experience (MDE + EECS 400 + TC 496)"]
        EECS_400["<b>EECS 400</b><br/>ECE Major Design Experience<br/>2 cr · FA26 · WN27"]:::mde
        EECS_401["<b>EECS 401</b> ★ MDE<br/>Special Topics Capstone Project<br/>4 cr"]:::mde
        EECS_427["<b>EECS 427</b> ★ MDE<br/>Very Large Scale Integrated (VLSI…<br/>4 cr · FA26 · WN27"]:::mde
        EECS_452["<b>EECS 452</b> ★ MDE<br/>Digital Signal Processing Design…<br/>4 cr · FA26 · WN27"]:::mde
        EECS_467["<b>EECS 467</b> ★ MDE<br/>Autonomous Robotics Design Experi…<br/>4 cr"]:::mde
        EECS_470["<b>EECS 470</b> ★ MDE<br/>Computer Architecture<br/>4 cr · FA26 · WN27"]:::mde
        EECS_472["<b>EECS 472</b> ★ MDE<br/>Computer Architecture Project<br/>4 cr · FA26 · WN27"]:::mde
        EECS_473["<b>EECS 473</b> ★ MDE<br/>Advanced Embedded Systems<br/>4 cr · FA26 · WN27"]:::mde
        EECS_496["<b>EECS 496</b><br/>Major Design Experience Professio…<br/>2 cr"]:::mde
        TCHNCLCM_496["<b>TCHNCLCM 496</b><br/>Advanced Technical Communication…<br/>2 cr · FA26 · WN27"]:::mde
    end
    subgraph external["Additional / External Prerequisites"]
        EECS_201["<b>EECS 201</b><br/>Computer Science Pragmatics<br/>2 cr · FA26 · WN27"]:::otherCourse
        EECS_376["<b>EECS 376</b><br/>Foundations of Computer Science<br/>4 cr · FA26 · WN27"]:::otherCourse
        MATH_214["<b>MATH 214</b><br/>Applied Linear Algebra<br/>4 cr · FA26 · WN27"]:::otherCourse
        MATH_217["<b>MATH 217</b><br/>Linear Algebra<br/>4 cr · FA26 · WN27"]:::otherCourse
    end

    %% OR / AND choice junctions
    OR_03ee6c0f{{"OR"}}:::orNode
    OR_96c7a1b1{{"OR"}}:::orNode
    OR_9c89441a{{"OR"}}:::orNode
    OR_a10cd0d3{{"OR"}}:::orNode
    OR_e8ed1dbb{{"OR"}}:::orNode
    OR_f1bc5a78{{"OR"}}:::orNode
    OR_f5dfced6{{"OR"}}:::orNode

    %% Prerequisite edges (solid = enforced, dashed = advisory)
    CHEM_130 -.->|adv co-req| CHEM_125
    CHEM_130 -.->|adv co-req| CHEM_126
    MATH_214 --> ECE_549
    EECS_301 --> OR_e8ed1dbb
    EECS_203 --> OR_e8ed1dbb
    OR_e8ed1dbb --> ECE_549
    ENGR_101 --> OR_f1bc5a78
    EECS_280 -->|co-req| OR_f1bc5a78
    EECS_281 -->|co-req| OR_f1bc5a78
    OR_f1bc5a78 --> EECS_201
    MATH_115 --> EECS_203
    MATH_116 --> EECS_215
    ENGR_101 --> OR_f5dfced6
    EECS_280 -->|co-req| OR_f5dfced6
    OR_f5dfced6 --> EECS_215
    PHYSICS_240 -->|co-req| EECS_215
    EECS_215 --> EECS_216
    MATH_216 -.->|adv co-req| EECS_216
    OR_f5dfced6 --> EECS_270
    ENGR_101 --> EECS_280
    EECS_203 --> EECS_281
    EECS_280 --> EECS_281
    EECS_201 -.-> EECS_281
    EECS_216 -.->|adv co-req| EECS_301
    EECS_215 --> EECS_312
    MATH_216 --> EECS_312
    EECS_215 --> EECS_320
    PHYSICS_240 --> EECS_320
    EECS_216 --> EECS_351
    EECS_203 --> OR_03ee6c0f
    EECS_270 --> OR_03ee6c0f
    OR_03ee6c0f --> EECS_370
    EECS_280 --> EECS_370
    EECS_270 --> EECS_373
    EECS_370 --> EECS_373
    EECS_280 --> EECS_376
    EECS_203 --> EECS_376
    TCHNCLCM_496 -.->|adv co-req| EECS_400
    EECS_401 -.->|adv co-req| OR_96c7a1b1
    EECS_427 -.->|adv co-req| OR_96c7a1b1
    EECS_452 -.->|adv co-req| OR_96c7a1b1
    EECS_467 -.->|adv co-req| OR_96c7a1b1
    EECS_470 -.->|adv co-req| OR_96c7a1b1
    EECS_472 -.->|adv co-req| OR_96c7a1b1
    EECS_473 -.->|adv co-req| OR_96c7a1b1
    OR_96c7a1b1 -.-> EECS_400
    EECS_270 --> EECS_427
    EECS_312 --> EECS_427
    PHYSICS_240 -.-> EECS_428
    MATH_215 -.-> EECS_428
    MATH_216 -.-> EECS_428
    EECS_281 --> EECS_442
    MATH_214 --> OR_a10cd0d3
    MATH_217 --> OR_a10cd0d3
    OR_a10cd0d3 --> EECS_442
    EECS_280 --> EECS_452
    EECS_351 --> EECS_452
    EECS_216 --> EECS_461
    EECS_281 --> EECS_467
    OR_a10cd0d3 --> EECS_467
    EECS_373 --> EECS_467
    EECS_270 --> EECS_470
    EECS_370 --> EECS_470
    EECS_281 --> EECS_471
    EECS_370 --> EECS_471
    EECS_470 --> EECS_472
    EECS_373 --> EECS_473
    EECS_215 --> OR_9c89441a
    EECS_281 --> OR_9c89441a
    OR_9c89441a --> EECS_473
    EECS_281 --> EECS_475
    EECS_376 -.-> EECS_475
    EECS_281 --> EECS_476
    OR_a10cd0d3 --> EECS_476
    EECS_203 --> EECS_478
    EECS_270 --> EECS_478
    EECS_280 --> EECS_479
    EECS_370 --> EECS_479
    MATH_214 -.-> EECS_479
    EECS_281 --> EECS_482
    EECS_370 --> EECS_482
    EECS_281 --> EECS_483
    EECS_370 --> EECS_483
    EECS_281 --> EECS_484
    EECS_281 --> EECS_485
    EECS_281 --> EECS_489
    EECS_370 --> EECS_489
    EECS_281 --> EECS_492
    MATH_115 -.->|adv co-req| ENGR_101
    MATH_115 --> MATH_116
    MATH_116 --> MATH_214
    MATH_116 --> MATH_215
    MATH_116 --> MATH_216
    MATH_215 --> MATH_217
    MATH_215 --> MATH_425
    MATH_116 -.->|adv co-req| PHYSICS_140
    PHYSICS_140 -.->|adv co-req| PHYSICS_141
    PHYSICS_140 --> PHYSICS_240
    MATH_215 -.->|adv co-req| PHYSICS_240
    PHYSICS_240 -.->|adv co-req| PHYSICS_241
    MATH_215 --> STATS_412
    TCHNCLCM_300 --> TCHNCLCM_496

    subgraph legend["Legend"]
        LEG_A["CoE Core"]:::coeCore
        LEG_B["CE Program Core"]:::ceCore
        LEG_C["Core Elective"]:::coreElective
        LEG_D["Upper-Level CE"]:::upperCe
        LEG_E["★ MDE Capstone"]:::mde
        LEG_OR{{"OR"}}:::orNode
        LEG_A -->|Enforced| LEG_B
        LEG_B -.->|Advisory| LEG_C
        LEG_C -->|co-req| LEG_D
        LEG_D --> LEG_OR --> LEG_E
    end

    classDef coeCore fill:#e8f1fa,stroke:#2b6cb0,color:#1a365d,stroke-width:1.5px
    classDef ceCore fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
    classDef coreElective fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
    classDef upperCe fill:#ede9fe,stroke:#7c3aed,color:#4c1d95,stroke-width:1.5px
    classDef mde fill:#fce7f3,stroke:#db2777,color:#831843,stroke-width:2.5px
    classDef otherCourse fill:#f8fafc,stroke:#64748b,color:#334155,stroke-width:1.5px
    classDef targetCourse fill:#fee2e2,stroke:#dc2626,color:#7f1d1d,stroke-width:3px
    classDef orNode fill:#f3f4f6,stroke:#6b7280,color:#111827,stroke-width:1.5px
    classDef andNode fill:#e5e7eb,stroke:#4b5563,color:#111827,stroke-width:1.5px
```

## Embedded Systems Track

```mermaid
%% B.S.E. Computer Engineering — Embedded Systems Track
flowchart TD
    subgraph coe_core["College of Engineering Core (Math, Science, Intro Engr)"]
        ENGR_101["<b>ENGR 101</b><br/>Introduction to Computers and Pro…<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_115["<b>MATH 115</b><br/>Calculus I<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_116["<b>MATH 116</b><br/>Calculus II<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_215["<b>MATH 215</b><br/>Calculus III<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_216["<b>MATH 216</b><br/>Intro to Differential Equations<br/>4 cr · FA26 · WN27"]:::coeCore
        PHYSICS_140["<b>PHYSICS 140</b><br/>General Physics I<br/>4 cr · FA26 · WN27"]:::coeCore
        PHYSICS_240["<b>PHYSICS 240</b><br/>General Physics II<br/>4 cr · FA26 · WN27"]:::coeCore
    end
    subgraph ce_core["CE Program Core (32 cr)"]
        EECS_203["<b>EECS 203</b><br/>Discrete Mathematics<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_215["<b>EECS 215</b><br/>Introduction to Electronic Circui…<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_216["<b>EECS 216</b><br/>Introduction to Signals and Syste…<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_270["<b>EECS 270</b><br/>Introduction to Logic Design<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_280["<b>EECS 280</b><br/>Programming and Introductory Data…<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_370["<b>EECS 370</b><br/>Introduction to Computer Organiza…<br/>4 cr · FA26 · WN27"]:::ceCore
        TCHNCLCM_300["<b>TCHNCLCM 300</b><br/>Technical Communication for Elect…<br/>1 cr · FA26 · WN27"]:::ceCore
    end
    subgraph core_electives["CE Core Electives (Choose 2 / 8 cr)"]
        EECS_281["<b>EECS 281</b><br/>Data Structures and Algorithms<br/>4 cr · FA26 · WN27"]:::coreElective
        EECS_373["<b>EECS 373</b><br/>Introduction to Embedded System D…<br/>4 cr · FA26 · WN27"]:::coreElective
    end
    subgraph upper_ce["Upper-Level CE Electives (10 cr total incl. MDE)"]
        EECS_461["<b>EECS 461</b><br/>Embedded Control Systems<br/>4 cr · FA26 · WN27"]:::upperCe
        EECS_482["<b>EECS 482</b><br/>Introduction to Operating Systems<br/>4 cr · FA26 · WN27"]:::upperCe
    end
    subgraph senior_design["Senior Design / Major Design Experience (MDE + EECS 400 + TC 496)"]
        EECS_400["<b>EECS 400</b><br/>ECE Major Design Experience<br/>2 cr · FA26 · WN27"]:::mde
        EECS_473["<b>EECS 473</b> ★ MDE<br/>Advanced Embedded Systems<br/>4 cr · FA26 · WN27"]:::mde
        TCHNCLCM_496["<b>TCHNCLCM 496</b><br/>Advanced Technical Communication…<br/>2 cr · FA26 · WN27"]:::mde
    end
    subgraph external["Additional / External Prerequisites"]
        EECS_201["<b>EECS 201</b><br/>Computer Science Pragmatics<br/>2 cr · FA26 · WN27"]:::otherCourse
    end

    %% OR / AND choice junctions
    OR_03ee6c0f{{"OR"}}:::orNode
    OR_9c89441a{{"OR"}}:::orNode
    OR_f1bc5a78{{"OR"}}:::orNode
    OR_f5dfced6{{"OR"}}:::orNode

    %% Prerequisite edges (solid = enforced, dashed = advisory)
    ENGR_101 --> OR_f1bc5a78
    EECS_280 -->|co-req| OR_f1bc5a78
    EECS_281 -->|co-req| OR_f1bc5a78
    OR_f1bc5a78 --> EECS_201
    MATH_115 --> EECS_203
    MATH_116 --> EECS_215
    ENGR_101 --> OR_f5dfced6
    EECS_280 -->|co-req| OR_f5dfced6
    OR_f5dfced6 --> EECS_215
    PHYSICS_240 -->|co-req| EECS_215
    EECS_215 --> EECS_216
    MATH_216 -.->|adv co-req| EECS_216
    OR_f5dfced6 --> EECS_270
    ENGR_101 --> EECS_280
    EECS_203 --> EECS_281
    EECS_280 --> EECS_281
    EECS_201 -.-> EECS_281
    EECS_203 --> OR_03ee6c0f
    EECS_270 --> OR_03ee6c0f
    OR_03ee6c0f --> EECS_370
    EECS_280 --> EECS_370
    EECS_270 --> EECS_373
    EECS_370 --> EECS_373
    TCHNCLCM_496 -.->|adv co-req| EECS_400
    EECS_473 -.->|adv co-req| EECS_400
    EECS_216 --> EECS_461
    EECS_373 --> EECS_473
    EECS_215 --> OR_9c89441a
    EECS_281 --> OR_9c89441a
    OR_9c89441a --> EECS_473
    EECS_281 --> EECS_482
    EECS_370 --> EECS_482
    MATH_115 -.->|adv co-req| ENGR_101
    MATH_115 --> MATH_116
    MATH_116 --> MATH_215
    MATH_116 --> MATH_216
    MATH_116 -.->|adv co-req| PHYSICS_140
    PHYSICS_140 --> PHYSICS_240
    MATH_215 -.->|adv co-req| PHYSICS_240
    TCHNCLCM_300 --> TCHNCLCM_496

    subgraph legend["Legend"]
        LEG_A["CoE Core"]:::coeCore
        LEG_B["CE Program Core"]:::ceCore
        LEG_C["Core Elective"]:::coreElective
        LEG_D["Upper-Level CE"]:::upperCe
        LEG_E["★ MDE Capstone"]:::mde
        LEG_OR{{"OR"}}:::orNode
        LEG_A -->|Enforced| LEG_B
        LEG_B -.->|Advisory| LEG_C
        LEG_C -->|co-req| LEG_D
        LEG_D --> LEG_OR --> LEG_E
    end

    classDef coeCore fill:#e8f1fa,stroke:#2b6cb0,color:#1a365d,stroke-width:1.5px
    classDef ceCore fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
    classDef coreElective fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
    classDef upperCe fill:#ede9fe,stroke:#7c3aed,color:#4c1d95,stroke-width:1.5px
    classDef mde fill:#fce7f3,stroke:#db2777,color:#831843,stroke-width:2.5px
    classDef otherCourse fill:#f8fafc,stroke:#64748b,color:#334155,stroke-width:1.5px
    classDef targetCourse fill:#fee2e2,stroke:#dc2626,color:#7f1d1d,stroke-width:3px
    classDef orNode fill:#f3f4f6,stroke:#6b7280,color:#111827,stroke-width:1.5px
    classDef andNode fill:#e5e7eb,stroke:#4b5563,color:#111827,stroke-width:1.5px
```

## Computer Architecture Track

```mermaid
%% B.S.E. Computer Engineering — Computer Architecture Track
flowchart TD
    subgraph coe_core["College of Engineering Core (Math, Science, Intro Engr)"]
        ENGR_101["<b>ENGR 101</b><br/>Introduction to Computers and Pro…<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_115["<b>MATH 115</b><br/>Calculus I<br/>4 cr · FA26 · WN27"]:::coeCore
    end
    subgraph ce_core["CE Program Core (32 cr)"]
        EECS_203["<b>EECS 203</b><br/>Discrete Mathematics<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_270["<b>EECS 270</b><br/>Introduction to Logic Design<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_280["<b>EECS 280</b><br/>Programming and Introductory Data…<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_370["<b>EECS 370</b><br/>Introduction to Computer Organiza…<br/>4 cr · FA26 · WN27"]:::ceCore
        TCHNCLCM_300["<b>TCHNCLCM 300</b><br/>Technical Communication for Elect…<br/>1 cr · FA26 · WN27"]:::ceCore
    end
    subgraph core_electives["CE Core Electives (Choose 2 / 8 cr)"]
        EECS_281["<b>EECS 281</b><br/>Data Structures and Algorithms<br/>4 cr · FA26 · WN27"]:::coreElective
        EECS_373["<b>EECS 373</b><br/>Introduction to Embedded System D…<br/>4 cr · FA26 · WN27"]:::coreElective
    end
    subgraph upper_ce["Upper-Level CE Electives (10 cr total incl. MDE)"]
        EECS_471["<b>EECS 471</b><br/>Applied Parallel Programming with…<br/>4 cr · FA26 · WN27"]:::upperCe
        EECS_482["<b>EECS 482</b><br/>Introduction to Operating Systems<br/>4 cr · FA26 · WN27"]:::upperCe
        EECS_483["<b>EECS 483</b><br/>Compiler Construction<br/>4 cr · WN27"]:::upperCe
    end
    subgraph senior_design["Senior Design / Major Design Experience (MDE + EECS 400 + TC 496)"]
        EECS_400["<b>EECS 400</b><br/>ECE Major Design Experience<br/>2 cr · FA26 · WN27"]:::mde
        EECS_470["<b>EECS 470</b> ★ MDE<br/>Computer Architecture<br/>4 cr · FA26 · WN27"]:::mde
        EECS_472["<b>EECS 472</b> ★ MDE<br/>Computer Architecture Project<br/>4 cr · FA26 · WN27"]:::mde
        TCHNCLCM_496["<b>TCHNCLCM 496</b><br/>Advanced Technical Communication…<br/>2 cr · FA26 · WN27"]:::mde
    end
    subgraph external["Additional / External Prerequisites"]
        EECS_201["<b>EECS 201</b><br/>Computer Science Pragmatics<br/>2 cr · FA26 · WN27"]:::otherCourse
    end

    %% OR / AND choice junctions
    OR_03ee6c0f{{"OR"}}:::orNode
    OR_3bf41d14{{"OR"}}:::orNode
    OR_f1bc5a78{{"OR"}}:::orNode
    OR_f5dfced6{{"OR"}}:::orNode

    %% Prerequisite edges (solid = enforced, dashed = advisory)
    ENGR_101 --> OR_f1bc5a78
    EECS_280 -->|co-req| OR_f1bc5a78
    EECS_281 -->|co-req| OR_f1bc5a78
    OR_f1bc5a78 --> EECS_201
    MATH_115 --> EECS_203
    ENGR_101 --> OR_f5dfced6
    EECS_280 -->|co-req| OR_f5dfced6
    OR_f5dfced6 --> EECS_270
    ENGR_101 --> EECS_280
    EECS_203 --> EECS_281
    EECS_280 --> EECS_281
    EECS_201 -.-> EECS_281
    EECS_203 --> OR_03ee6c0f
    EECS_270 --> OR_03ee6c0f
    OR_03ee6c0f --> EECS_370
    EECS_280 --> EECS_370
    EECS_270 --> EECS_373
    EECS_370 --> EECS_373
    TCHNCLCM_496 -.->|adv co-req| EECS_400
    EECS_470 -.->|adv co-req| OR_3bf41d14
    EECS_472 -.->|adv co-req| OR_3bf41d14
    OR_3bf41d14 -.-> EECS_400
    EECS_270 --> EECS_470
    EECS_370 --> EECS_470
    EECS_281 --> EECS_471
    EECS_370 --> EECS_471
    EECS_470 --> EECS_472
    EECS_281 --> EECS_482
    EECS_370 --> EECS_482
    EECS_281 --> EECS_483
    EECS_370 --> EECS_483
    MATH_115 -.->|adv co-req| ENGR_101
    TCHNCLCM_300 --> TCHNCLCM_496

    subgraph legend["Legend"]
        LEG_A["CoE Core"]:::coeCore
        LEG_B["CE Program Core"]:::ceCore
        LEG_C["Core Elective"]:::coreElective
        LEG_D["Upper-Level CE"]:::upperCe
        LEG_E["★ MDE Capstone"]:::mde
        LEG_OR{{"OR"}}:::orNode
        LEG_A -->|Enforced| LEG_B
        LEG_B -.->|Advisory| LEG_C
        LEG_C -->|co-req| LEG_D
        LEG_D --> LEG_OR --> LEG_E
    end

    classDef coeCore fill:#e8f1fa,stroke:#2b6cb0,color:#1a365d,stroke-width:1.5px
    classDef ceCore fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
    classDef coreElective fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
    classDef upperCe fill:#ede9fe,stroke:#7c3aed,color:#4c1d95,stroke-width:1.5px
    classDef mde fill:#fce7f3,stroke:#db2777,color:#831843,stroke-width:2.5px
    classDef otherCourse fill:#f8fafc,stroke:#64748b,color:#334155,stroke-width:1.5px
    classDef targetCourse fill:#fee2e2,stroke:#dc2626,color:#7f1d1d,stroke-width:3px
    classDef orNode fill:#f3f4f6,stroke:#6b7280,color:#111827,stroke-width:1.5px
    classDef andNode fill:#e5e7eb,stroke:#4b5563,color:#111827,stroke-width:1.5px
```

## VLSI & Chip Design Track

```mermaid
%% B.S.E. Computer Engineering — VLSI & Chip Design Track
flowchart TD
    subgraph coe_core["College of Engineering Core (Math, Science, Intro Engr)"]
        ENGR_101["<b>ENGR 101</b><br/>Introduction to Computers and Pro…<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_115["<b>MATH 115</b><br/>Calculus I<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_116["<b>MATH 116</b><br/>Calculus II<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_215["<b>MATH 215</b><br/>Calculus III<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_216["<b>MATH 216</b><br/>Intro to Differential Equations<br/>4 cr · FA26 · WN27"]:::coeCore
        PHYSICS_140["<b>PHYSICS 140</b><br/>General Physics I<br/>4 cr · FA26 · WN27"]:::coeCore
        PHYSICS_240["<b>PHYSICS 240</b><br/>General Physics II<br/>4 cr · FA26 · WN27"]:::coeCore
    end
    subgraph ce_core["CE Program Core (32 cr)"]
        EECS_203["<b>EECS 203</b><br/>Discrete Mathematics<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_215["<b>EECS 215</b><br/>Introduction to Electronic Circui…<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_270["<b>EECS 270</b><br/>Introduction to Logic Design<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_280["<b>EECS 280</b><br/>Programming and Introductory Data…<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_370["<b>EECS 370</b><br/>Introduction to Computer Organiza…<br/>4 cr · FA26 · WN27"]:::ceCore
        TCHNCLCM_300["<b>TCHNCLCM 300</b><br/>Technical Communication for Elect…<br/>1 cr · FA26 · WN27"]:::ceCore
    end
    subgraph core_electives["CE Core Electives (Choose 2 / 8 cr)"]
        EECS_312["<b>EECS 312</b><br/>Digital Integrated Circuits<br/>4 cr · FA26 · WN27"]:::coreElective
    end
    subgraph upper_ce["Upper-Level CE Electives (10 cr total incl. MDE)"]
        EECS_478["<b>EECS 478</b><br/>Logic Circuit Synthesis and Optim…<br/>4 cr · WN27"]:::upperCe
    end
    subgraph senior_design["Senior Design / Major Design Experience (MDE + EECS 400 + TC 496)"]
        EECS_400["<b>EECS 400</b><br/>ECE Major Design Experience<br/>2 cr · FA26 · WN27"]:::mde
        EECS_427["<b>EECS 427</b> ★ MDE<br/>Very Large Scale Integrated (VLSI…<br/>4 cr · FA26 · WN27"]:::mde
        EECS_470["<b>EECS 470</b> ★ MDE<br/>Computer Architecture<br/>4 cr · FA26 · WN27"]:::mde
        TCHNCLCM_496["<b>TCHNCLCM 496</b><br/>Advanced Technical Communication…<br/>2 cr · FA26 · WN27"]:::mde
    end

    %% OR / AND choice junctions
    OR_03ee6c0f{{"OR"}}:::orNode
    OR_f5dfced6{{"OR"}}:::orNode
    OR_fb92ab82{{"OR"}}:::orNode

    %% Prerequisite edges (solid = enforced, dashed = advisory)
    MATH_115 --> EECS_203
    MATH_116 --> EECS_215
    ENGR_101 --> OR_f5dfced6
    EECS_280 -->|co-req| OR_f5dfced6
    OR_f5dfced6 --> EECS_215
    PHYSICS_240 -->|co-req| EECS_215
    OR_f5dfced6 --> EECS_270
    ENGR_101 --> EECS_280
    EECS_215 --> EECS_312
    MATH_216 --> EECS_312
    EECS_203 --> OR_03ee6c0f
    EECS_270 --> OR_03ee6c0f
    OR_03ee6c0f --> EECS_370
    EECS_280 --> EECS_370
    TCHNCLCM_496 -.->|adv co-req| EECS_400
    EECS_427 -.->|adv co-req| OR_fb92ab82
    EECS_470 -.->|adv co-req| OR_fb92ab82
    OR_fb92ab82 -.-> EECS_400
    EECS_270 --> EECS_427
    EECS_312 --> EECS_427
    EECS_270 --> EECS_470
    EECS_370 --> EECS_470
    EECS_203 --> EECS_478
    EECS_270 --> EECS_478
    MATH_115 -.->|adv co-req| ENGR_101
    MATH_115 --> MATH_116
    MATH_116 --> MATH_215
    MATH_116 --> MATH_216
    MATH_116 -.->|adv co-req| PHYSICS_140
    PHYSICS_140 --> PHYSICS_240
    MATH_215 -.->|adv co-req| PHYSICS_240
    TCHNCLCM_300 --> TCHNCLCM_496

    subgraph legend["Legend"]
        LEG_A["CoE Core"]:::coeCore
        LEG_B["CE Program Core"]:::ceCore
        LEG_C["Core Elective"]:::coreElective
        LEG_D["Upper-Level CE"]:::upperCe
        LEG_E["★ MDE Capstone"]:::mde
        LEG_OR{{"OR"}}:::orNode
        LEG_A -->|Enforced| LEG_B
        LEG_B -.->|Advisory| LEG_C
        LEG_C -->|co-req| LEG_D
        LEG_D --> LEG_OR --> LEG_E
    end

    classDef coeCore fill:#e8f1fa,stroke:#2b6cb0,color:#1a365d,stroke-width:1.5px
    classDef ceCore fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
    classDef coreElective fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
    classDef upperCe fill:#ede9fe,stroke:#7c3aed,color:#4c1d95,stroke-width:1.5px
    classDef mde fill:#fce7f3,stroke:#db2777,color:#831843,stroke-width:2.5px
    classDef otherCourse fill:#f8fafc,stroke:#64748b,color:#334155,stroke-width:1.5px
    classDef targetCourse fill:#fee2e2,stroke:#dc2626,color:#7f1d1d,stroke-width:3px
    classDef orNode fill:#f3f4f6,stroke:#6b7280,color:#111827,stroke-width:1.5px
    classDef andNode fill:#e5e7eb,stroke:#4b5563,color:#111827,stroke-width:1.5px
```

## Robotics & Vision Track

```mermaid
%% B.S.E. Computer Engineering — Robotics & Vision Track
flowchart TD
    subgraph coe_core["College of Engineering Core (Math, Science, Intro Engr)"]
        ENGR_101["<b>ENGR 101</b><br/>Introduction to Computers and Pro…<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_115["<b>MATH 115</b><br/>Calculus I<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_116["<b>MATH 116</b><br/>Calculus II<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_215["<b>MATH 215</b><br/>Calculus III<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_216["<b>MATH 216</b><br/>Intro to Differential Equations<br/>4 cr · FA26 · WN27"]:::coeCore
        PHYSICS_140["<b>PHYSICS 140</b><br/>General Physics I<br/>4 cr · FA26 · WN27"]:::coeCore
        PHYSICS_240["<b>PHYSICS 240</b><br/>General Physics II<br/>4 cr · FA26 · WN27"]:::coeCore
    end
    subgraph ce_core["CE Program Core (32 cr)"]
        EECS_203["<b>EECS 203</b><br/>Discrete Mathematics<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_215["<b>EECS 215</b><br/>Introduction to Electronic Circui…<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_216["<b>EECS 216</b><br/>Introduction to Signals and Syste…<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_270["<b>EECS 270</b><br/>Introduction to Logic Design<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_280["<b>EECS 280</b><br/>Programming and Introductory Data…<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_370["<b>EECS 370</b><br/>Introduction to Computer Organiza…<br/>4 cr · FA26 · WN27"]:::ceCore
        TCHNCLCM_300["<b>TCHNCLCM 300</b><br/>Technical Communication for Elect…<br/>1 cr · FA26 · WN27"]:::ceCore
    end
    subgraph core_electives["CE Core Electives (Choose 2 / 8 cr)"]
        EECS_281["<b>EECS 281</b><br/>Data Structures and Algorithms<br/>4 cr · FA26 · WN27"]:::coreElective
        EECS_351["<b>EECS 351</b><br/>Introduction to Digital Signal Pr…<br/>4 cr · FA26 · WN27"]:::coreElective
        EECS_373["<b>EECS 373</b><br/>Introduction to Embedded System D…<br/>4 cr · FA26 · WN27"]:::coreElective
    end
    subgraph upper_ce["Upper-Level CE Electives (10 cr total incl. MDE)"]
        EECS_442["<b>EECS 442</b><br/>Computer Vision<br/>4 cr · FA26 · WN27"]:::upperCe
        EECS_461["<b>EECS 461</b><br/>Embedded Control Systems<br/>4 cr · FA26 · WN27"]:::upperCe
        EECS_492["<b>EECS 492</b><br/>Introduction to Artificial Intell…<br/>4 cr · FA26 · WN27"]:::upperCe
    end
    subgraph senior_design["Senior Design / Major Design Experience (MDE + EECS 400 + TC 496)"]
        EECS_400["<b>EECS 400</b><br/>ECE Major Design Experience<br/>2 cr · FA26 · WN27"]:::mde
        EECS_452["<b>EECS 452</b> ★ MDE<br/>Digital Signal Processing Design…<br/>4 cr · FA26 · WN27"]:::mde
        EECS_467["<b>EECS 467</b> ★ MDE<br/>Autonomous Robotics Design Experi…<br/>4 cr"]:::mde
        TCHNCLCM_496["<b>TCHNCLCM 496</b><br/>Advanced Technical Communication…<br/>2 cr · FA26 · WN27"]:::mde
    end
    subgraph external["Additional / External Prerequisites"]
        EECS_201["<b>EECS 201</b><br/>Computer Science Pragmatics<br/>2 cr · FA26 · WN27"]:::otherCourse
        MATH_214["<b>MATH 214</b><br/>Applied Linear Algebra<br/>4 cr · FA26 · WN27"]:::otherCourse
        MATH_217["<b>MATH 217</b><br/>Linear Algebra<br/>4 cr · FA26 · WN27"]:::otherCourse
    end

    %% OR / AND choice junctions
    OR_03ee6c0f{{"OR"}}:::orNode
    OR_59275299{{"OR"}}:::orNode
    OR_a10cd0d3{{"OR"}}:::orNode
    OR_f1bc5a78{{"OR"}}:::orNode
    OR_f5dfced6{{"OR"}}:::orNode

    %% Prerequisite edges (solid = enforced, dashed = advisory)
    ENGR_101 --> OR_f1bc5a78
    EECS_280 -->|co-req| OR_f1bc5a78
    EECS_281 -->|co-req| OR_f1bc5a78
    OR_f1bc5a78 --> EECS_201
    MATH_115 --> EECS_203
    MATH_116 --> EECS_215
    ENGR_101 --> OR_f5dfced6
    EECS_280 -->|co-req| OR_f5dfced6
    OR_f5dfced6 --> EECS_215
    PHYSICS_240 -->|co-req| EECS_215
    EECS_215 --> EECS_216
    MATH_216 -.->|adv co-req| EECS_216
    OR_f5dfced6 --> EECS_270
    ENGR_101 --> EECS_280
    EECS_203 --> EECS_281
    EECS_280 --> EECS_281
    EECS_201 -.-> EECS_281
    EECS_216 --> EECS_351
    EECS_203 --> OR_03ee6c0f
    EECS_270 --> OR_03ee6c0f
    OR_03ee6c0f --> EECS_370
    EECS_280 --> EECS_370
    EECS_270 --> EECS_373
    EECS_370 --> EECS_373
    TCHNCLCM_496 -.->|adv co-req| EECS_400
    EECS_452 -.->|adv co-req| OR_59275299
    EECS_467 -.->|adv co-req| OR_59275299
    OR_59275299 -.-> EECS_400
    EECS_281 --> EECS_442
    MATH_214 --> OR_a10cd0d3
    MATH_217 --> OR_a10cd0d3
    OR_a10cd0d3 --> EECS_442
    EECS_280 --> EECS_452
    EECS_351 --> EECS_452
    EECS_216 --> EECS_461
    EECS_281 --> EECS_467
    OR_a10cd0d3 --> EECS_467
    EECS_373 --> EECS_467
    EECS_281 --> EECS_492
    MATH_115 -.->|adv co-req| ENGR_101
    MATH_115 --> MATH_116
    MATH_116 --> MATH_214
    MATH_116 --> MATH_215
    MATH_116 --> MATH_216
    MATH_215 --> MATH_217
    MATH_116 -.->|adv co-req| PHYSICS_140
    PHYSICS_140 --> PHYSICS_240
    MATH_215 -.->|adv co-req| PHYSICS_240
    TCHNCLCM_300 --> TCHNCLCM_496

    subgraph legend["Legend"]
        LEG_A["CoE Core"]:::coeCore
        LEG_B["CE Program Core"]:::ceCore
        LEG_C["Core Elective"]:::coreElective
        LEG_D["Upper-Level CE"]:::upperCe
        LEG_E["★ MDE Capstone"]:::mde
        LEG_OR{{"OR"}}:::orNode
        LEG_A -->|Enforced| LEG_B
        LEG_B -.->|Advisory| LEG_C
        LEG_C -->|co-req| LEG_D
        LEG_D --> LEG_OR --> LEG_E
    end

    classDef coeCore fill:#e8f1fa,stroke:#2b6cb0,color:#1a365d,stroke-width:1.5px
    classDef ceCore fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
    classDef coreElective fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
    classDef upperCe fill:#ede9fe,stroke:#7c3aed,color:#4c1d95,stroke-width:1.5px
    classDef mde fill:#fce7f3,stroke:#db2777,color:#831843,stroke-width:2.5px
    classDef otherCourse fill:#f8fafc,stroke:#64748b,color:#334155,stroke-width:1.5px
    classDef targetCourse fill:#fee2e2,stroke:#dc2626,color:#7f1d1d,stroke-width:3px
    classDef orNode fill:#f3f4f6,stroke:#6b7280,color:#111827,stroke-width:1.5px
    classDef andNode fill:#e5e7eb,stroke:#4b5563,color:#111827,stroke-width:1.5px
```

## Systems & Software Track

```mermaid
%% B.S.E. Computer Engineering — Systems & Software Track
flowchart TD
    subgraph coe_core["College of Engineering Core (Math, Science, Intro Engr)"]
        ENGR_101["<b>ENGR 101</b><br/>Introduction to Computers and Pro…<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_115["<b>MATH 115</b><br/>Calculus I<br/>4 cr · FA26 · WN27"]:::coeCore
    end
    subgraph ce_core["CE Program Core (32 cr)"]
        EECS_203["<b>EECS 203</b><br/>Discrete Mathematics<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_270["<b>EECS 270</b><br/>Introduction to Logic Design<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_280["<b>EECS 280</b><br/>Programming and Introductory Data…<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_370["<b>EECS 370</b><br/>Introduction to Computer Organiza…<br/>4 cr · FA26 · WN27"]:::ceCore
        TCHNCLCM_300["<b>TCHNCLCM 300</b><br/>Technical Communication for Elect…<br/>1 cr · FA26 · WN27"]:::ceCore
    end
    subgraph core_electives["CE Core Electives (Choose 2 / 8 cr)"]
        EECS_281["<b>EECS 281</b><br/>Data Structures and Algorithms<br/>4 cr · FA26 · WN27"]:::coreElective
    end
    subgraph upper_ce["Upper-Level CE Electives (10 cr total incl. MDE)"]
        EECS_482["<b>EECS 482</b><br/>Introduction to Operating Systems<br/>4 cr · FA26 · WN27"]:::upperCe
        EECS_483["<b>EECS 483</b><br/>Compiler Construction<br/>4 cr · WN27"]:::upperCe
        EECS_484["<b>EECS 484</b><br/>Database Management Systems<br/>4 cr · FA26 · WN27"]:::upperCe
        EECS_485["<b>EECS 485</b><br/>Web Systems<br/>4 cr · FA26 · WN27"]:::upperCe
        EECS_489["<b>EECS 489</b><br/>Computer Networks<br/>4 cr · FA26 · WN27"]:::upperCe
    end
    subgraph senior_design["Senior Design / Major Design Experience (MDE + EECS 400 + TC 496)"]
        EECS_400["<b>EECS 400</b><br/>ECE Major Design Experience<br/>2 cr · FA26 · WN27"]:::mde
        EECS_401["<b>EECS 401</b> ★ MDE<br/>Special Topics Capstone Project<br/>4 cr"]:::mde
        TCHNCLCM_496["<b>TCHNCLCM 496</b><br/>Advanced Technical Communication…<br/>2 cr · FA26 · WN27"]:::mde
    end
    subgraph external["Additional / External Prerequisites"]
        EECS_201["<b>EECS 201</b><br/>Computer Science Pragmatics<br/>2 cr · FA26 · WN27"]:::otherCourse
    end

    %% OR / AND choice junctions
    OR_03ee6c0f{{"OR"}}:::orNode
    OR_f1bc5a78{{"OR"}}:::orNode
    OR_f5dfced6{{"OR"}}:::orNode

    %% Prerequisite edges (solid = enforced, dashed = advisory)
    ENGR_101 --> OR_f1bc5a78
    EECS_280 -->|co-req| OR_f1bc5a78
    EECS_281 -->|co-req| OR_f1bc5a78
    OR_f1bc5a78 --> EECS_201
    MATH_115 --> EECS_203
    ENGR_101 --> OR_f5dfced6
    EECS_280 -->|co-req| OR_f5dfced6
    OR_f5dfced6 --> EECS_270
    ENGR_101 --> EECS_280
    EECS_203 --> EECS_281
    EECS_280 --> EECS_281
    EECS_201 -.-> EECS_281
    EECS_203 --> OR_03ee6c0f
    EECS_270 --> OR_03ee6c0f
    OR_03ee6c0f --> EECS_370
    EECS_280 --> EECS_370
    TCHNCLCM_496 -.->|adv co-req| EECS_400
    EECS_401 -.->|adv co-req| EECS_400
    EECS_281 --> EECS_482
    EECS_370 --> EECS_482
    EECS_281 --> EECS_483
    EECS_370 --> EECS_483
    EECS_281 --> EECS_484
    EECS_281 --> EECS_485
    EECS_281 --> EECS_489
    EECS_370 --> EECS_489
    MATH_115 -.->|adv co-req| ENGR_101
    TCHNCLCM_300 --> TCHNCLCM_496

    subgraph legend["Legend"]
        LEG_A["CoE Core"]:::coeCore
        LEG_B["CE Program Core"]:::ceCore
        LEG_C["Core Elective"]:::coreElective
        LEG_D["Upper-Level CE"]:::upperCe
        LEG_E["★ MDE Capstone"]:::mde
        LEG_OR{{"OR"}}:::orNode
        LEG_A -->|Enforced| LEG_B
        LEG_B -.->|Advisory| LEG_C
        LEG_C -->|co-req| LEG_D
        LEG_D --> LEG_OR --> LEG_E
    end

    classDef coeCore fill:#e8f1fa,stroke:#2b6cb0,color:#1a365d,stroke-width:1.5px
    classDef ceCore fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
    classDef coreElective fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
    classDef upperCe fill:#ede9fe,stroke:#7c3aed,color:#4c1d95,stroke-width:1.5px
    classDef mde fill:#fce7f3,stroke:#db2777,color:#831843,stroke-width:2.5px
    classDef otherCourse fill:#f8fafc,stroke:#64748b,color:#334155,stroke-width:1.5px
    classDef targetCourse fill:#fee2e2,stroke:#dc2626,color:#7f1d1d,stroke-width:3px
    classDef orNode fill:#f3f4f6,stroke:#6b7280,color:#111827,stroke-width:1.5px
    classDef andNode fill:#e5e7eb,stroke:#4b5563,color:#111827,stroke-width:1.5px
```

## Quantum Computing & Engineering Track

```mermaid
%% B.S.E. Computer Engineering — Quantum Computing & Engineering Track
flowchart TD
    subgraph coe_core["College of Engineering Core (Math, Science, Intro Engr)"]
        ENGR_101["<b>ENGR 101</b><br/>Introduction to Computers and Pro…<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_115["<b>MATH 115</b><br/>Calculus I<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_116["<b>MATH 116</b><br/>Calculus II<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_215["<b>MATH 215</b><br/>Calculus III<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_216["<b>MATH 216</b><br/>Intro to Differential Equations<br/>4 cr · FA26 · WN27"]:::coeCore
        PHYSICS_140["<b>PHYSICS 140</b><br/>General Physics I<br/>4 cr · FA26 · WN27"]:::coeCore
        PHYSICS_240["<b>PHYSICS 240</b><br/>General Physics II<br/>4 cr · FA26 · WN27"]:::coeCore
    end
    subgraph ce_core["CE Program Core (32 cr)"]
        EECS_203["<b>EECS 203</b><br/>Discrete Mathematics<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_215["<b>EECS 215</b><br/>Introduction to Electronic Circui…<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_216["<b>EECS 216</b><br/>Introduction to Signals and Syste…<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_270["<b>EECS 270</b><br/>Introduction to Logic Design<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_280["<b>EECS 280</b><br/>Programming and Introductory Data…<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_301["<b>EECS 301</b><br/>Probabilistic Methods in Engineer…<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_370["<b>EECS 370</b><br/>Introduction to Computer Organiza…<br/>4 cr · FA26 · WN27"]:::ceCore
        TCHNCLCM_300["<b>TCHNCLCM 300</b><br/>Technical Communication for Elect…<br/>1 cr · FA26 · WN27"]:::ceCore
    end
    subgraph upper_ce["Upper-Level CE Electives (10 cr total incl. MDE)"]
        ECE_549["<b>ECE 549</b><br/>Introduction to Quantum Computati…<br/>3 cr"]:::upperCe
        EECS_320["<b>EECS 320</b><br/>Introduction to Semiconductor Dev…<br/>4 cr · FA26 · WN27"]:::upperCe
        EECS_428["<b>EECS 428</b><br/>Introduction to Quantum Nanotechn…<br/>3 cr · FA26"]:::upperCe
        EECS_479["<b>EECS 479</b><br/>Introduction to Quantum Computing<br/>4 cr · FA26 · WN27"]:::upperCe
    end
    subgraph senior_design["Senior Design / Major Design Experience (MDE + EECS 400 + TC 496)"]
        EECS_400["<b>EECS 400</b><br/>ECE Major Design Experience<br/>2 cr · FA26 · WN27"]:::mde
        EECS_470["<b>EECS 470</b> ★ MDE<br/>Computer Architecture<br/>4 cr · FA26 · WN27"]:::mde
        TCHNCLCM_496["<b>TCHNCLCM 496</b><br/>Advanced Technical Communication…<br/>2 cr · FA26 · WN27"]:::mde
    end
    subgraph external["Additional / External Prerequisites"]
        MATH_214["<b>MATH 214</b><br/>Applied Linear Algebra<br/>4 cr · FA26 · WN27"]:::otherCourse
    end

    %% OR / AND choice junctions
    OR_03ee6c0f{{"OR"}}:::orNode
    OR_e8ed1dbb{{"OR"}}:::orNode
    OR_f5dfced6{{"OR"}}:::orNode

    %% Prerequisite edges (solid = enforced, dashed = advisory)
    MATH_214 --> ECE_549
    EECS_301 --> OR_e8ed1dbb
    EECS_203 --> OR_e8ed1dbb
    OR_e8ed1dbb --> ECE_549
    MATH_115 --> EECS_203
    MATH_116 --> EECS_215
    ENGR_101 --> OR_f5dfced6
    EECS_280 -->|co-req| OR_f5dfced6
    OR_f5dfced6 --> EECS_215
    PHYSICS_240 -->|co-req| EECS_215
    EECS_215 --> EECS_216
    MATH_216 -.->|adv co-req| EECS_216
    OR_f5dfced6 --> EECS_270
    ENGR_101 --> EECS_280
    EECS_216 -.->|adv co-req| EECS_301
    EECS_215 --> EECS_320
    PHYSICS_240 --> EECS_320
    EECS_203 --> OR_03ee6c0f
    EECS_270 --> OR_03ee6c0f
    OR_03ee6c0f --> EECS_370
    EECS_280 --> EECS_370
    TCHNCLCM_496 -.->|adv co-req| EECS_400
    EECS_470 -.->|adv co-req| EECS_400
    PHYSICS_240 -.-> EECS_428
    MATH_215 -.-> EECS_428
    MATH_216 -.-> EECS_428
    EECS_270 --> EECS_470
    EECS_370 --> EECS_470
    EECS_280 --> EECS_479
    EECS_370 --> EECS_479
    MATH_214 -.-> EECS_479
    MATH_115 -.->|adv co-req| ENGR_101
    MATH_115 --> MATH_116
    MATH_116 --> MATH_214
    MATH_116 --> MATH_215
    MATH_116 --> MATH_216
    MATH_116 -.->|adv co-req| PHYSICS_140
    PHYSICS_140 --> PHYSICS_240
    MATH_215 -.->|adv co-req| PHYSICS_240
    TCHNCLCM_300 --> TCHNCLCM_496

    subgraph legend["Legend"]
        LEG_A["CoE Core"]:::coeCore
        LEG_B["CE Program Core"]:::ceCore
        LEG_C["Core Elective"]:::coreElective
        LEG_D["Upper-Level CE"]:::upperCe
        LEG_E["★ MDE Capstone"]:::mde
        LEG_OR{{"OR"}}:::orNode
        LEG_A -->|Enforced| LEG_B
        LEG_B -.->|Advisory| LEG_C
        LEG_C -->|co-req| LEG_D
        LEG_D --> LEG_OR --> LEG_E
    end

    classDef coeCore fill:#e8f1fa,stroke:#2b6cb0,color:#1a365d,stroke-width:1.5px
    classDef ceCore fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
    classDef coreElective fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
    classDef upperCe fill:#ede9fe,stroke:#7c3aed,color:#4c1d95,stroke-width:1.5px
    classDef mde fill:#fce7f3,stroke:#db2777,color:#831843,stroke-width:2.5px
    classDef otherCourse fill:#f8fafc,stroke:#64748b,color:#334155,stroke-width:1.5px
    classDef targetCourse fill:#fee2e2,stroke:#dc2626,color:#7f1d1d,stroke-width:3px
    classDef orNode fill:#f3f4f6,stroke:#6b7280,color:#111827,stroke-width:1.5px
    classDef andNode fill:#e5e7eb,stroke:#4b5563,color:#111827,stroke-width:1.5px
```

## Senior Design / Major Design Experience (MDE)

```mermaid
%% B.S.E. Computer Engineering — Senior Design / Major Design Experience (MDE)
flowchart TD
    subgraph coe_core["College of Engineering Core (Math, Science, Intro Engr)"]
        ENGR_101["<b>ENGR 101</b><br/>Introduction to Computers and Pro…<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_115["<b>MATH 115</b><br/>Calculus I<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_116["<b>MATH 116</b><br/>Calculus II<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_215["<b>MATH 215</b><br/>Calculus III<br/>4 cr · FA26 · WN27"]:::coeCore
        MATH_216["<b>MATH 216</b><br/>Intro to Differential Equations<br/>4 cr · FA26 · WN27"]:::coeCore
        PHYSICS_140["<b>PHYSICS 140</b><br/>General Physics I<br/>4 cr · FA26 · WN27"]:::coeCore
        PHYSICS_240["<b>PHYSICS 240</b><br/>General Physics II<br/>4 cr · FA26 · WN27"]:::coeCore
    end
    subgraph ce_core["CE Program Core (32 cr)"]
        EECS_203["<b>EECS 203</b><br/>Discrete Mathematics<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_215["<b>EECS 215</b><br/>Introduction to Electronic Circui…<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_216["<b>EECS 216</b><br/>Introduction to Signals and Syste…<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_270["<b>EECS 270</b><br/>Introduction to Logic Design<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_280["<b>EECS 280</b><br/>Programming and Introductory Data…<br/>4 cr · FA26 · WN27"]:::ceCore
        EECS_370["<b>EECS 370</b><br/>Introduction to Computer Organiza…<br/>4 cr · FA26 · WN27"]:::ceCore
        TCHNCLCM_300["<b>TCHNCLCM 300</b><br/>Technical Communication for Elect…<br/>1 cr · FA26 · WN27"]:::ceCore
    end
    subgraph core_electives["CE Core Electives (Choose 2 / 8 cr)"]
        EECS_281["<b>EECS 281</b><br/>Data Structures and Algorithms<br/>4 cr · FA26 · WN27"]:::coreElective
        EECS_312["<b>EECS 312</b><br/>Digital Integrated Circuits<br/>4 cr · FA26 · WN27"]:::coreElective
        EECS_351["<b>EECS 351</b><br/>Introduction to Digital Signal Pr…<br/>4 cr · FA26 · WN27"]:::coreElective
        EECS_373["<b>EECS 373</b><br/>Introduction to Embedded System D…<br/>4 cr · FA26 · WN27"]:::coreElective
    end
    subgraph senior_design["Senior Design / Major Design Experience (MDE + EECS 400 + TC 496)"]
        EECS_400["<b>EECS 400</b><br/>ECE Major Design Experience<br/>2 cr · FA26 · WN27"]:::mde
        EECS_401["<b>EECS 401</b> ★ MDE<br/>Special Topics Capstone Project<br/>4 cr"]:::mde
        EECS_427["<b>EECS 427</b> ★ MDE<br/>Very Large Scale Integrated (VLSI…<br/>4 cr · FA26 · WN27"]:::mde
        EECS_452["<b>EECS 452</b> ★ MDE<br/>Digital Signal Processing Design…<br/>4 cr · FA26 · WN27"]:::mde
        EECS_467["<b>EECS 467</b> ★ MDE<br/>Autonomous Robotics Design Experi…<br/>4 cr"]:::mde
        EECS_470["<b>EECS 470</b> ★ MDE<br/>Computer Architecture<br/>4 cr · FA26 · WN27"]:::mde
        EECS_472["<b>EECS 472</b> ★ MDE<br/>Computer Architecture Project<br/>4 cr · FA26 · WN27"]:::mde
        EECS_473["<b>EECS 473</b> ★ MDE<br/>Advanced Embedded Systems<br/>4 cr · FA26 · WN27"]:::mde
        TCHNCLCM_496["<b>TCHNCLCM 496</b><br/>Advanced Technical Communication…<br/>2 cr · FA26 · WN27"]:::mde
    end
    subgraph external["Additional / External Prerequisites"]
        EECS_201["<b>EECS 201</b><br/>Computer Science Pragmatics<br/>2 cr · FA26 · WN27"]:::otherCourse
        MATH_214["<b>MATH 214</b><br/>Applied Linear Algebra<br/>4 cr · FA26 · WN27"]:::otherCourse
        MATH_217["<b>MATH 217</b><br/>Linear Algebra<br/>4 cr · FA26 · WN27"]:::otherCourse
    end

    %% OR / AND choice junctions
    OR_03ee6c0f{{"OR"}}:::orNode
    OR_96c7a1b1{{"OR"}}:::orNode
    OR_9c89441a{{"OR"}}:::orNode
    OR_a10cd0d3{{"OR"}}:::orNode
    OR_f1bc5a78{{"OR"}}:::orNode
    OR_f5dfced6{{"OR"}}:::orNode

    %% Prerequisite edges (solid = enforced, dashed = advisory)
    ENGR_101 --> OR_f1bc5a78
    EECS_280 -->|co-req| OR_f1bc5a78
    EECS_281 -->|co-req| OR_f1bc5a78
    OR_f1bc5a78 --> EECS_201
    MATH_115 --> EECS_203
    MATH_116 --> EECS_215
    ENGR_101 --> OR_f5dfced6
    EECS_280 -->|co-req| OR_f5dfced6
    OR_f5dfced6 --> EECS_215
    PHYSICS_240 -->|co-req| EECS_215
    EECS_215 --> EECS_216
    MATH_216 -.->|adv co-req| EECS_216
    OR_f5dfced6 --> EECS_270
    ENGR_101 --> EECS_280
    EECS_203 --> EECS_281
    EECS_280 --> EECS_281
    EECS_201 -.-> EECS_281
    EECS_215 --> EECS_312
    MATH_216 --> EECS_312
    EECS_216 --> EECS_351
    EECS_203 --> OR_03ee6c0f
    EECS_270 --> OR_03ee6c0f
    OR_03ee6c0f --> EECS_370
    EECS_280 --> EECS_370
    EECS_270 --> EECS_373
    EECS_370 --> EECS_373
    TCHNCLCM_496 -.->|adv co-req| EECS_400
    EECS_401 -.->|adv co-req| OR_96c7a1b1
    EECS_427 -.->|adv co-req| OR_96c7a1b1
    EECS_452 -.->|adv co-req| OR_96c7a1b1
    EECS_467 -.->|adv co-req| OR_96c7a1b1
    EECS_470 -.->|adv co-req| OR_96c7a1b1
    EECS_472 -.->|adv co-req| OR_96c7a1b1
    EECS_473 -.->|adv co-req| OR_96c7a1b1
    OR_96c7a1b1 -.-> EECS_400
    EECS_270 --> EECS_427
    EECS_312 --> EECS_427
    EECS_280 --> EECS_452
    EECS_351 --> EECS_452
    EECS_281 --> EECS_467
    MATH_214 --> OR_a10cd0d3
    MATH_217 --> OR_a10cd0d3
    OR_a10cd0d3 --> EECS_467
    EECS_373 --> EECS_467
    EECS_270 --> EECS_470
    EECS_370 --> EECS_470
    EECS_470 --> EECS_472
    EECS_373 --> EECS_473
    EECS_215 --> OR_9c89441a
    EECS_281 --> OR_9c89441a
    OR_9c89441a --> EECS_473
    MATH_115 -.->|adv co-req| ENGR_101
    MATH_115 --> MATH_116
    MATH_116 --> MATH_214
    MATH_116 --> MATH_215
    MATH_116 --> MATH_216
    MATH_215 --> MATH_217
    MATH_116 -.->|adv co-req| PHYSICS_140
    PHYSICS_140 --> PHYSICS_240
    MATH_215 -.->|adv co-req| PHYSICS_240
    TCHNCLCM_300 --> TCHNCLCM_496

    subgraph legend["Legend"]
        LEG_A["CoE Core"]:::coeCore
        LEG_B["CE Program Core"]:::ceCore
        LEG_C["Core Elective"]:::coreElective
        LEG_D["Upper-Level CE"]:::upperCe
        LEG_E["★ MDE Capstone"]:::mde
        LEG_OR{{"OR"}}:::orNode
        LEG_A -->|Enforced| LEG_B
        LEG_B -.->|Advisory| LEG_C
        LEG_C -->|co-req| LEG_D
        LEG_D --> LEG_OR --> LEG_E
    end

    classDef coeCore fill:#e8f1fa,stroke:#2b6cb0,color:#1a365d,stroke-width:1.5px
    classDef ceCore fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
    classDef coreElective fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
    classDef upperCe fill:#ede9fe,stroke:#7c3aed,color:#4c1d95,stroke-width:1.5px
    classDef mde fill:#fce7f3,stroke:#db2777,color:#831843,stroke-width:2.5px
    classDef otherCourse fill:#f8fafc,stroke:#64748b,color:#334155,stroke-width:1.5px
    classDef targetCourse fill:#fee2e2,stroke:#dc2626,color:#7f1d1d,stroke-width:3px
    classDef orNode fill:#f3f4f6,stroke:#6b7280,color:#111827,stroke-width:1.5px
    classDef andNode fill:#e5e7eb,stroke:#4b5563,color:#111827,stroke-width:1.5px
```
