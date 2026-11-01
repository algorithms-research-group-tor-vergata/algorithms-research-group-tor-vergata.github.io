---
title: Research
description: Theoretical research on streaming and sketching, graph algorithms, distributed dynamics and cryptocurrency networks.
intro: We work in theoretical computer science, developing algorithms and data structures and studying the mathematical behavior of distributed systems and networks.
---

## Streaming and sketching {#streaming-and-sketching}

We design randomized algorithms and compact data structures for processing large datasets under memory and update-time constraints. Our interests include streaming and fully dynamic data, similarity estimation and approximate similarity search. We study how sketches retain useful information as elements are inserted or deleted, and how they support queries on sets and graph neighborhoods.

Our focus is on the trade-offs between memory usage, approximation quality, update cost and query time, together with the probabilistic guarantees that randomized summaries can provide. We combine probabilistic analysis with algorithm engineering to understand both the theoretical performance of these structures and their behavior on large datasets.

**Selected papers**

- [Maintaining k-MinHash Signatures over Fully-Dynamic Data Streams with Recovery](https://doi.org/10.1145/3701551.3703491) — WSDM 2025.
- [Approximate 2-hop neighborhoods on incremental graphs: An efficient lazy approach](https://doi.org/10.14778/3749646.3749665) — PVLDB 2025.

## Graph algorithms {#graph-algorithms}

We study sparse graph representations and data structures for distance and reachability queries. Our interests include graph spanners, fault-tolerant shortest-path structures and temporal graphs. We investigate trade-offs between representation size, distance distortion, query time and update cost, developing algorithmic constructions and bounds on achievable performance.

We consider both static constructions and data structures that support changes to the input, including temporal graphs with time-dependent edge availability. A recurring question is how graph structure, path constraints and the presence of failures affect the guarantees that an algorithm can provide. Our methods combine combinatorial constructions, approximation algorithms and lower-bound arguments.

**Selected papers**

- [Graph Spanners for Group Steiner Distances](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ESA.2024.25) — ESA 2024.
- [Temporal Queries for Dynamic Temporal Forests](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ISAAC.2024.11) — ISAAC 2024.

## Distributed algorithms and dynamics {#distributed-systems}

We study randomized distributed algorithms and stochastic dynamics for consensus, opinion formation and information dissemination. Our interests include gossip protocols and the computational role of limited local information and memory. We analyze how local update rules, activation schedules and network topology affect convergence and the efficiency of information spreading.

We also investigate evolving random networks with node arrivals, departures and changing connections. Our work relates local connection rules to global properties such as connectivity and expansion, and examines how these properties influence dissemination under churn. We use probabilistic and combinatorial analysis to establish convergence and spreading-time bounds and to understand the capabilities and limitations of simple distributed processes.

**Selected papers**

- [The Minority Dynamics and the Power of Synchronicity](https://doi.org/10.1137/1.9781611977912.144) — SODA 2024.
- [Expansion and flooding in dynamic random networks with node churn](https://doi.org/10.1002/rsa.21133) — Random Structures & Algorithms 2023.

## Blockchain and payment-channel networks {#blockchain}

We study algorithmic and probabilistic aspects of cryptocurrency networks, with particular attention to the peer-to-peer infrastructure of Bitcoin and to payment-channel networks such as Lightning. Our interests include network formation, peer discovery, connectivity under churn and the relationship between local connection rules and the resulting global topology.

For payment-channel networks, we investigate how topology, channel capacities and the flow of payments affect liquidity and payment reliability. This work connects stochastic processes on graphs with questions about the evolution of decentralized networks. We combine mathematical models and probabilistic analysis with measurements and simulation, using empirical observations to inform the models and assess which structural and dynamical features they capture.

**Selected papers**

- [Payment-failure times for random Lightning paths](https://doi.org/10.1109/BRAINS67003.2025.11302927) — BRAINS 2025.
- [How Bitcoin Forms Its Network: Peer-Table Sampling and Structural Properties](https://arxiv.org/abs/2609.07609) — Preprint, 2026.

---

See [Publications](/publications/) for further work and [People](/members/) for group members and collaborators.
