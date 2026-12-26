# Deploying ATSResume Publicly on Amazon EKS

This guide deploys the unified **ATSResume** container (FastAPI backend + built React SPA + Tesseract OCR) onto **Amazon EKS**, exposed publicly over HTTPS via **AWS Load Balancer Controller (ALB)**, **ACM TLS**, and **Route 53**.

> **Important Architectural Notes for Public Hosting**
> 1. **Single-replica SQLite:** `k8s/04-deployment.yaml` sets `replicas: 1` with `strategy: Recreate` and an EBS `gp3` PVC (`ReadWriteOnce`). Before scaling horizontally (`replicas > 1`), migrate persistence to Amazon RDS (PostgreSQL) and temporary documents to S3.
> 2. **Protect public APIs:** Because this app handles personal resume data and can call Gemini using your API key, always set a strong `LOCAL_AUTH_TOKEN` (or place Amazon Cognito / OIDC / WAF authentication on the ALB).
> 3. **No secrets in git:** Use `k8s/02-secret.example.yaml` as a template only; create real secrets via `kubectl` or **AWS Secrets Manager + External Secrets Operator**.
> 4. **Multi-user privacy:** The default app shares one SQLite DB. Do not expose real multi-user resumes publicly without adding per-user authentication and tenant isolation.

---

## Step 1 — Set environment variables
```bash
export AWS_REGION=ap-south-1
export CLUSTER_NAME=atsresume-eks
export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export ECR_REPO=atsresume
export IMAGE_TAG=1.0.0
export ECR_URI="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${ECR_REPO}"
export DOMAIN=ats.example.com
```

## Step 2 — Create ECR repository & push Docker image
```bash
aws ecr create-repository \
  --repository-name "$ECR_REPO" \
  --region "$AWS_REGION" \
  --image-scanning-configuration scanOnPush=true \
  --encryption-configuration encryptionType=AES256

aws ecr get-login-password --region "$AWS_REGION" \
  | docker login --username AWS --password-stdin "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"

# Build from repository root (multi-stage: React dist + Python FastAPI + Tesseract)
docker build --platform linux/amd64 -t "${ECR_URI}:${IMAGE_TAG}" .
docker push "${ECR_URI}:${IMAGE_TAG}"
```

*(Optional local smoke test before pushing:)*
```bash
docker run --rm -p 8000:8000 "${ECR_URI}:${IMAGE_TAG}"
# Open http://localhost:8000 and verify /api/health
```

## Step 3 — Create EKS cluster (skip if you already have one)
```bash
eksctl create cluster \
  --name "$CLUSTER_NAME" \
  --region "$AWS_REGION" \
  --version 1.32 \
  --nodegroup-name standard-workers \
  --node-type t3.medium \
  --nodes 2 --nodes-min 1 --nodes-max 3 \
  --managed \
  --with-oidc

aws eks update-kubeconfig --name "$CLUSTER_NAME" --region "$AWS_REGION"
```

## Step 4 — Install EBS CSI Driver (`gp3` PVC support)
```bash
eksctl create iamserviceaccount \
  --name ebs-csi-controller-sa \
  --namespace kube-system \
  --cluster "$CLUSTER_NAME" \
  --region "$AWS_REGION" \
  --role-name AmazonEKS_EBS_CSI_DriverRole \
  --attach-policy-arn arn:aws:iam::aws:policy/service-role/AmazonEBSCSIDriverPolicy \
  --approve

eksctl create addon \
  --name aws-ebs-csi-driver \
  --cluster "$CLUSTER_NAME" \
  --region "$AWS_REGION" \
  --service-account-role-arn "arn:aws:iam::${AWS_ACCOUNT_ID}:role/AmazonEKS_EBS_CSI_DriverRole" \
  --force

# Ensure a gp3 StorageClass exists
kubectl get sc gp3 || cat <<'EOF' | kubectl apply -f -
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: gp3
provisioner: ebs.csi.aws.com
volumeBindingMode: WaitForFirstConsumer
parameters:
  type: gp3
  encrypted: "true"
EOF
```

## Step 5 — Install AWS Load Balancer Controller (ALB Ingress)
```bash
curl -fsSL -o iam_policy.json \
  https://raw.githubusercontent.com/kubernetes-sigs/aws-load-balancer-controller/main/docs/install/iam_policy.json

aws iam create-policy \
  --policy-name AWSLoadBalancerControllerIAMPolicy \
  --policy-document file://iam_policy.json

eksctl create iamserviceaccount \
  --cluster "$CLUSTER_NAME" \
  --namespace kube-system \
  --name aws-load-balancer-controller \
  --role-name AmazonEKSLoadBalancerControllerRole \
  --attach-policy-arn "arn:aws:iam::${AWS_ACCOUNT_ID}:policy/AWSLoadBalancerControllerIAMPolicy" \
  --region "$AWS_REGION" \
  --approve

helm repo add eks https://aws.github.io/eks-charts && helm repo update
VPC_ID=$(aws eks describe-cluster --name "$CLUSTER_NAME" --region "$AWS_REGION" --query "cluster.resourcesVpcConfig.vpcId" --output text)

helm upgrade --install aws-load-balancer-controller eks/aws-load-balancer-controller \
  -n kube-system \
  --set clusterName="$CLUSTER_NAME" \
  --set serviceAccount.create=false \
  --set serviceAccount.name=aws-load-balancer-controller \
  --set region="$AWS_REGION" \
  --set vpcId="$VPC_ID"

kubectl -n kube-system rollout status deployment/aws-load-balancer-controller
```

## Step 6 — Request ACM TLS Certificate & Configure Route 53
```bash
CERT_ARN=$(aws acm request-certificate \
  --domain-name "$DOMAIN" \
  --validation-method DNS \
  --region "$AWS_REGION" \
  --query CertificateArn --output text)
echo "Validate DNS CNAME shown in ACM console/CLI for: $CERT_ARN"
aws acm describe-certificate --certificate-arn "$CERT_ARN" --region "$AWS_REGION"
```

Wait until status is `ISSUED` before creating the HTTPS Ingress.

## Step 7 — Create Namespace, ConfigMap, Secrets & Deploy
```bash
kubectl apply -f k8s/00-namespace.yaml

# Update CORS_ORIGINS to https://$DOMAIN first
sed -i "s|https://ats.example.com|https://${DOMAIN}|g" k8s/01-configmap.yaml
kubectl apply -f k8s/01-configmap.yaml

# Generate a strong auth token and create secret (no secrets committed to git!)
AUTH_TOKEN=$(python3 -c "import secrets; print(secrets.token_urlsafe(32))")
echo "Save this LOCAL_AUTH_TOKEN securely: $AUTH_TOKEN"

kubectl -n atsresume create secret generic atsresume-secrets \
  --from-literal=LOCAL_AUTH_TOKEN="$AUTH_TOKEN" \
  --from-literal=GEMINI_API_KEY="${GEMINI_API_KEY:-}" \
  --dry-run=client -o yaml | kubectl apply -f -

kubectl apply -f k8s/03-pvc.yaml

# Replace image placeholder and apply Deployment, Service, NetworkPolicy
sed "s|<AWS_ACCOUNT_ID>.dkr.ecr.<AWS_REGION>.amazonaws.com/atsresume:1.0.0|${ECR_URI}:${IMAGE_TAG}|g" \
  k8s/04-deployment.yaml | kubectl apply -f -

kubectl apply -f k8s/05-service.yaml
kubectl apply -f k8s/07-networkpolicy.yaml

# Replace host & ACM cert ARN and apply ALB Ingress
sed -e "s|ats.example.com|${DOMAIN}|g" \
    -e "s|arn:aws:acm:<AWS_REGION>:<AWS_ACCOUNT_ID>:certificate/<CERT_ID>|${CERT_ARN}|g" \
  k8s/06-ingress-alb.yaml | kubectl apply -f -
```

## Step 8 — Point DNS & Verify Public Exposure
```bash
kubectl -n atsresume rollout status deployment/atsresume
kubectl -n atsresume get ingress atsresume-ingress

# Get ALB DNS name, then create a Route 53 Alias/CNAME record for $DOMAIN -> ALB DNS
ALB_DNS=$(kubectl -n atsresume get ingress atsresume-ingress -o jsonpath='{.status.loadBalancer.ingress[0].hostname}')
echo "Point ${DOMAIN} -> ${ALB_DNS}"

# After DNS propagates:
curl -fsS "https://${DOMAIN}/api/health"
curl -fsS -H "Authorization: Bearer ${AUTH_TOKEN}" "https://${DOMAIN}/api/analysis/profiles" | jq length
```

> **Note on Auth in the Browser UI:** `LOCAL_AUTH_TOKEN` protects all `/api/*` routes. If you want end users to log into the React web UI directly in a browser without passing a Bearer header, attach **Amazon Cognito User Pool** authentication directly on the ALB Ingress annotations (`alb.ingress.kubernetes.io/auth-type: cognito`) and leave `LOCAL_AUTH_TOKEN` blank inside the cluster (while restricting `NetworkPolicy` ingress strictly to the VPC/ALB CIDR).

## Step 9 — Updating & Rollback
```bash
# Push a new tag, then roll out
kubectl -n atsresume set image deployment/atsresume atsresume="${ECR_URI}:1.0.1"
kubectl -n atsresume rollout status deployment/atsresume

# Roll back if needed
kubectl -n atsresume rollout undo deployment/atsresume
```

## Step 10 — Cleanup (avoid ongoing AWS charges)
```bash
kubectl delete -f k8s/06-ingress-alb.yaml
kubectl delete namespace atsresume
eksctl delete cluster --name "$CLUSTER_NAME" --region "$AWS_REGION"
aws ecr delete-repository --repository-name "$ECR_REPO" --region "$AWS_REGION" --force
```

## Quick Alternative: Quick Test Without a Domain / ACM
If you only want a temporary HTTP test URL with no ACM cert yet:
- Remove the `certificate-arn`, `ssl-redirect`, and `HTTPS:443` annotations from `k8s/06-ingress-alb.yaml` and drop `host: ats.example.com`.
- **Warning:** Do **not** upload real resumes or enter API keys over plain HTTP.
