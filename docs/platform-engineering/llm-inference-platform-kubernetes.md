# LLM Inference Platform on Kubernetes: GPUs, vLLM, and Queue-Based Autoscaling

!!! info "Skill metadata"
    **Name** `llm-inference-platform-kubernetes` · **Level** `senior` · **Tags** `llm-inference` `gpu` `vllm` `kubernetes` `keda` `platform-engineering`

    Self-hosted LLM inference on Kubernetes: managed model API versus self-hosting with a cost-per-million-tokens calculation, GPU node pools with taints, the NVIDIA GPU Operator and Dynamic Resource Allocation, MIG and time-slicing GPU sharing, a vLLM Deployment with a startupProbe for slow weight loading, KEDA autoscaling on queued requests, and time to first token metrics. Use when GPU nodes sit idle at night or overnight, when model pods keep restarting while weights load, or when deciding whether to host an open-weights model or pay per token.

    Source: [`skills/platform-engineering/llm-inference-platform-kubernetes/SKILL.md`](https://github.com/mchittineni/cloud-platform-skills/blob/main/skills/platform-engineering/llm-inference-platform-kubernetes/SKILL.md)


## When to Use This Skill

**Triggers — load this skill when:**

- A team must choose between a managed model API and serving an open-weights model itself
- GPU node pools need scheduling, sharing, or spot-capacity decisions for model servers
- A vLLM (or similar) model server restarts, scales on the wrong signal, or costs too much when idle
- Inference latency must be measured as time to first token and tokens per second

**Route elsewhere when:**

- Prompt injection, jailbreaks, or tool abuse by the model -> `ai-agent-security-llm-threats`
- Cost governance, commitments, and showback -> `finops-framework-inform-optimize-operate`
- Generic EKS node autoscaling with Karpenter -> `aws-eks-enterprise-patterns`
- GKE tenancy and namespace isolation -> `gcp-gke-autopilot-multi-tenant`
- Generic probes and graceful shutdown for ordinary services -> `cloud-native-microservices-patterns`

Out of scope: training and fine-tuning. This skill covers serving a model that already exists.

Examples checked against Kubernetes 1.38, vLLM 0.35, KEDA 2.21, and NVIDIA GPU Operator v26.7.

## 1. Model Server: vLLM Deployment with Slow-Load-Safe Probes

The failure this prevents: a 70 GB model takes 5–15 minutes to download and load into GPU memory, a liveness probe with `initialDelaySeconds: 60` fails, kubelet kills the container, and the pod restarts forever without ever serving. `startupProbe` holds off liveness and readiness until the first success, so the load window is `failureThreshold × periodSeconds`.

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata: { name: model-cache, namespace: inference }
spec:
  accessModes: ["ReadWriteMany"]        # replicas on different nodes share one cache; RWO blocks the second node
  resources: { requests: { storage: 200Gi } }
---
apiVersion: apps/v1
kind: Deployment
metadata: { name: vllm-llama, namespace: inference }
spec:
  replicas: 1
  selector: { matchLabels: { app: vllm-llama } }
  template:
    metadata: { labels: { app: vllm-llama } }
    spec:
      tolerations:
        - key: nvidia.com/gpu            # lets the pod onto the tainted GPU pool
          operator: Exists
          effect: NoSchedule
      terminationGracePeriodSeconds: 60  # let in-flight generations finish
      containers:
        - name: vllm
          image: vllm/vllm-openai:v0.35.0   # pin; never :latest on GPU nodes
          args: ["--model", "meta-llama/Llama-3.1-8B-Instruct", "--port", "8000", "--max-model-len", "8192"]
          env:
            - name: HF_TOKEN
              valueFrom:
                secretKeyRef: { name: hf-token, key: token }   # never inline the token
          ports: [{ name: http, containerPort: 8000 }]
          resources:
            limits: { nvidia.com/gpu: 1, memory: 48Gi }
            requests: { nvidia.com/gpu: 1, cpu: "4", memory: 48Gi }
          startupProbe:                  # up to 120 x 10s = 20 min for download + load
            httpGet: { path: /health, port: http }
            periodSeconds: 10
            failureThreshold: 120
          readinessProbe:                # gates traffic once loaded
            httpGet: { path: /health, port: http }
            periodSeconds: 5
            failureThreshold: 3
          livenessProbe:                 # only runs after startupProbe succeeds
            httpGet: { path: /health, port: http }
            periodSeconds: 15
            failureThreshold: 4
          volumeMounts:
            - { name: model-cache, mountPath: /root/.cache/huggingface }
            - { name: dshm, mountPath: /dev/shm }
      volumes:
        - { name: model-cache, persistentVolumeClaim: { claimName: model-cache } }
        - name: dshm                     # PyTorch uses shared memory; the 64Mi default breaks tensor parallel
          emptyDir: { medium: Memory, sizeLimit: 16Gi }
---
apiVersion: v1
kind: Service
metadata: { name: vllm-llama, namespace: inference }
spec:
  selector: { app: vllm-llama }
  ports: [{ name: http, port: 8000, targetPort: http }]   # OpenAI-compatible API and /metrics
```

Liveness must not kill a loading pod: a restart throws away the partially loaded weights and starts the clock again, so an aggressive liveness probe turns a slow start into a permanent crash loop. Size `failureThreshold` from the measured worst-case cold load, not the happy path.

## 2. Managed API or Self-Hosted: the Cost Calculation

| Factor | Managed API (Bedrock, Vertex AI, Azure AI Foundry / Azure OpenAI) | Self-hosted (vLLM on GPU nodes) |
| --- | --- | --- |
| Billing | Per token; zero cost at zero traffic | Per GPU-hour whether busy or idle |
| Models | Provider catalogue, incl. closed frontier models | Open-weights models you can license |
| Data path | Provider's endpoint, under its data terms | Stays in your cluster and VPC |
| Ops burden | None for serving | Drivers, capacity, scaling, upgrades, on-call |
| Wins when | Spiky or low traffic, need a closed model | High sustained utilization, data residency, custom models |

Self-hosted cost per 1M tokens:

```text
cost_per_1M = gpu_usd_per_hour / (tokens_per_sec * 3600 * utilization) * 1_000_000
```

Worked example, **illustrative numbers only** — measure your own throughput and price your own region:

```python
gpu_usd_per_hour = 4.00   # illustrative on-demand price for one GPU node
tokens_per_sec = 1500     # illustrative aggregate output throughput with batching
for utilization in (1.0, 0.4, 0.1):
    cost = gpu_usd_per_hour / (tokens_per_sec * 3600 * utilization) * 1_000_000
    print(f"{utilization:.0%} busy -> ${cost:.2f} per 1M tokens")
# 100% -> $0.74, 40% -> $1.85, 10% -> $7.41
```

Utilization is the whole argument: a GPU idle all night still bills, so the same node is 10x dearer per token at 10% busy than at 100%. Compare the result to the managed per-token price for an equivalent model; if self-hosting only wins at utilization you have never observed, use the API.

## 3. GPU Node Pools, Device Exposure, and Sharing

**Taints keep ordinary pods off GPUs.** Taint every GPU pool `nvidia.com/gpu=present:NoSchedule` (GKE applies this automatically; elsewhere set it on the node pool) and give model servers the toleration. Without it, a log shipper or batch job lands on a GPU node and the autoscaler can never remove that expensive node.

| Device exposure | What it is | Choose when |
| --- | --- | --- |
| NVIDIA device plugin | Advertises `nvidia.com/gpu` as a countable extended resource | Drivers are baked into the node image (most managed GPU pools) |
| NVIDIA GPU Operator | Installs driver, container toolkit, device plugin, DCGM exporter, MIG manager | Self-managed nodes, or you want one operator owning the GPU stack |
| Dynamic Resource Allocation (DRA) | `resource.k8s.io/v1` ResourceClaim and DeviceClass; stable since Kubernetes 1.34 | You need attribute-based selection (GPU model, memory) or partitioning beyond a count; requires a DRA driver |

| Sharing mode | Isolation | Trade-off |
| --- | --- | --- |
| MIG | Hardware memory and fault isolation | Fixed slice sizes; supported GPUs only (e.g. A100, H100) |
| Time-slicing | None — no memory or fault isolation | One pod can OOM the GPU for all; fine for dev, risky for prod |
| MPS | Concurrent kernels with per-client limits | Better throughput than time-slicing, but a fault in one client affects all |

**Spot GPUs**: cheapest capacity and the scarcest; interruption notice is about 2 minutes on AWS and 30 seconds on GCP and Azure — shorter than a cold model load. Run spot only behind on-demand baseline replicas, so an interruption degrades capacity instead of taking the model offline.

## 4. Autoscale on Queue Depth, Not CPU

CPU barely moves on a GPU-bound server, so a CPU-based HPA never scales. Scale on vLLM's own queue:

```yaml
apiVersion: keda.sh/v1alpha1
kind: ScaledObject
metadata: { name: vllm-llama, namespace: inference }
spec:
  scaleTargetRef: { name: vllm-llama }
  minReplicaCount: 1                 # 0 means every first request waits for a full model load
  maxReplicaCount: 8
  advanced:
    horizontalPodAutoscalerConfig:
      behavior:
        scaleDown:
          stabilizationWindowSeconds: 600  # keep the highest recommendation from the last 10 minutes
          policies:
            - type: Pods
              value: 1                     # remove at most one warm replica per five minutes
              periodSeconds: 300
  triggers:
    - type: prometheus
      metadata:
        serverAddress: http://prometheus.monitoring.svc:9090
        query: sum(vllm:num_requests_waiting{namespace="inference"})
        threshold: "5"               # waiting requests per replica before adding one
```

**Scale-to-zero caveats.** KEDA’s `cooldownPeriod` applies only to the final step down to zero. With a minimum of one replica, the HPA controls scale-in as shown above. Scaling to zero is the fix for GPU nodes idling at night, but cold start equals node provisioning plus model load — often minutes. At zero replicas no vLLM pod exists to report `vllm:num_requests_waiting`, so the wake-up signal must come from outside the pods (gateway request rate, a queue length). Use it for internal batch or business-hours workloads, or schedule `minReplicaCount` down overnight; keep one warm replica for user-facing chat.

## 5. What to Measure

| Signal | vLLM metric | Why it matters |
| --- | --- | --- |
| Time to first token (TTFT) | `vllm:time_to_first_token_seconds` | What users feel as "is it responding"; dominated by queueing and prefill |
| Inter-token latency | `vllm:inter_token_latency_seconds` | Streaming smoothness; tokens per second per request is its inverse |
| Queue time | `vllm:request_queue_time_seconds` | Rising queue time with flat ITL means add replicas, not tuning |
| Running / waiting | `vllm:num_requests_running`, `vllm:num_requests_waiting` | Concurrency and the autoscaling signal |
| KV cache | `vllm:kv_cache_usage_perc` | Near 1.0 means preemption and recomputation; cut `--max-model-len` or add GPUs |

Alert on p95 TTFT and queue time, not on GPU utilization alone — a GPU at 100% can still be serving users badly.

## 6. Best Practices & Anti-Patterns

- **Do** pin the image tag and model revision. **Don't** run `:latest` — a new vLLM release changes defaults and a rescheduled pod silently serves different behaviour.
- **Do** pre-populate a shared weight cache. **Don't** download weights from Hugging Face on every pod start; it multiplies cold start and rate-limits you at the worst moment.
- **Do** size `startupProbe` from measured cold load. **Don't** reuse a web service's liveness settings — the result is a model pod restarting forever while weights load.
- **Do** scale on waiting requests. **Don't** use a CPU HPA on GPU servers — it never fires while users queue.
- **Do** set `--max-model-len` to what the product needs. **Don't** leave the model's maximum context — KV cache fills, batch size collapses, and throughput drops.
- **Do** read the cost formula with real utilization. **Don't** quote 100%-busy cost per token to justify buying GPUs that will sit idle overnight.

## Sources

Last checked: 2026-12-18

- [vLLM: Using Kubernetes](https://docs.vllm.ai/en/latest/deployment/k8s.html) — `vllm/vllm-openai` image, port 8000, `/health` probes, HF token from a Secret, `/dev/shm` volume
- [vLLM: Metrics](https://docs.vllm.ai/en/latest/design/metrics.html) — `vllm:num_requests_waiting`, TTFT, inter-token latency, queue time and KV cache metric names
- [Kubernetes: Dynamic Resource Allocation](https://kubernetes.io/docs/concepts/scheduling-eviction/dynamic-resource-allocation/) — DRA is stable and its API objects
- [KEDA: Prometheus scaler](https://keda.sh/docs/latest/scalers/prometheus/) — ScaledObject trigger fields `serverAddress`, `query`, `threshold`
- [NVIDIA GPU Operator: Time-Slicing GPUs](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-sharing.html) — time-slicing has no memory or fault isolation; MIG does
