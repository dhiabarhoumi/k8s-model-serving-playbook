import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

const errorRate = new Rate('errors');
const latencyTrend = new Trend('generate_latency');

export const options = {
  stages: [
    { duration: '1m', target: 25 },
    { duration: '3m', target: 50 },
    { duration: '1m', target: 0 },
  ],
  thresholds: {
    'http_req_duration': ['p(95)<3000'],
    'errors': ['rate<0.005'],
  },
};

const BASE_URL = __ENV.GATEWAY_URL || 'http://gateway.ml-ops.svc.cluster.local';

const PROMPTS = [
  'Write a haiku about Kubernetes',
  'Explain machine learning in simple terms',
  'What is GitOps?',
  'Describe the benefits of canary deployments',
];

export default function () {
  const prompt = PROMPTS[Math.floor(Math.random() * PROMPTS.length)];
  
  const payload = JSON.stringify({
    model: 'phi-2',
    prompt: prompt,
    max_tokens: 100,
    temperature: 0.7,
  });

  const params = {
    headers: {
      'Content-Type': 'application/json',
      'X-Api-Key': 'k6-load-test',
    },
    timeout: '5s',
  };

  const response = http.post(`${BASE_URL}/generate`, payload, params);

  latencyTrend.add(response.timings.duration);
  errorRate.add(response.status !== 200);

  check(response, {
    'status is 200': (r) => r.status === 200,
    'has generated text': (r) => {
      try {
        const body = JSON.parse(r.body);
        return body.generated_text && body.generated_text.length > 0;
      } catch {
        return false;
      }
    },
  });

  sleep(1);
}
