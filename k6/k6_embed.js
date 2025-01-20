import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate, Trend } from 'k6/metrics';

// Custom metrics
const errorRate = new Rate('errors');
const latencyTrend = new Trend('embed_latency');

export const options = {
  stages: [
    { duration: '30s', target: 50 },   // Ramp up
    { duration: '2m', target: 100 },   // Sustained load
    { duration: '1m', target: 150 },   // Peak
    { duration: '30s', target: 0 },    // Ramp down
  ],
  thresholds: {
    'http_req_duration': ['p(95)<350'],  // 95% under 350ms
    'errors': ['rate<0.01'],              // Error rate < 1%
  },
};

const BASE_URL = __ENV.GATEWAY_URL || 'http://gateway.ml-ops.svc.cluster.local';

export default function () {
  const payload = JSON.stringify({
    model: 'bge-small',
    input: [
      'This is a sample text for embedding generation.',
      'K6 load testing for ML inference endpoints.',
    ],
  });

  const params = {
    headers: {
      'Content-Type': 'application/json',
      'X-Api-Key': 'k6-load-test',
    },
    timeout: '2s',
  };

  const response = http.post(`${BASE_URL}/embed`, payload, params);

  // Record metrics
  latencyTrend.add(response.timings.duration);
  errorRate.add(response.status !== 200);

  // Assertions
  check(response, {
    'status is 200': (r) => r.status === 200,
    'response has embeddings': (r) => {
      try {
        const body = JSON.parse(r.body);
        return body.embeddings && body.embeddings.length > 0;
      } catch {
        return false;
      }
    },
    'latency < 500ms': (r) => r.timings.duration < 500,
  });

  sleep(0.1);
}

export function handleSummary(data) {
  return {
    'stdout': textSummary(data, { indent: ' ', enableColors: true }),
    '/tmp/k6-summary.json': JSON.stringify(data),
  };
}
