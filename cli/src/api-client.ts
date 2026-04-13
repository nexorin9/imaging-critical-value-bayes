/**
 * API Client for Imaging Critical Value Bayes Alert System
 * Communicates with the Python Flask REST API
 */

import axios, { AxiosInstance, AxiosError } from "axios";
import * as dotenv from "dotenv";

// Load environment variables
dotenv.config();

// Types
export interface Alert {
  exam_id: string;
  patient_id: string;
  exam_type: string;
  dept_name: string;
  doctor_id: string;
  doctor_name: string | null;
  posterior_prob: number;
  risk_level: "low" | "medium" | "high" | "critical";
  severity_score: number;
  issued_at: string;
  elapsed_minutes: number;
  message: string;
  alert_time: string;
  critical_value: string;
  dept_priority: number;
  exam_severity: number;
  distribution: string;
  confirmed_at: string | null;
}

export interface AlertsResponse {
  total: number;
  alerts: Alert[];
}

export interface InferResult {
  found: boolean;
  result?: Record<string, unknown>;
  exam_id?: string;
  message?: string;
}

export interface InferCurvePoint {
  time_minutes: number;
  prob: number;
}

export interface InferCurveResponse {
  found: boolean;
  exam_id: string;
  current_elapsed: number;
  current_prob: number;
  curve: InferCurvePoint[];
}

export interface Stats {
  total: number;
  risk_distribution: Record<string, number>;
  dept_distribution: Record<string, number>;
  unhandled: number;
  handled: number;
  avg_score: number;
  max_score: number;
  total_inference_records?: number;
  total_unconfirmed?: number;
  total_confirmed?: number;
  generated_at?: string;
}

export interface Department {
  name: string;
  alert_count: number;
}

export interface ConfirmResponse {
  success: boolean;
  exam_id: string;
  confirmed_at: string;
  message: string;
}

export interface HealthResponse {
  status: string;
  version: string;
  timestamp: string;
}

export interface ApiError {
  error: string;
  type: string;
}

export interface GetAlertsParams {
  threshold?: number;
  dept?: string;
  windowMinutes?: number;
  riskLevel?: string;
}

// Custom error class for API errors
export class ApiClientError extends Error {
  constructor(
    message: string,
    public statusCode?: number,
    public response?: ApiError
  ) {
    super(message);
    this.name = "ApiClientError";
  }
}

// API Client class
export class ApiClient {
  private client: AxiosInstance;
  private baseUrl: string;

  constructor(baseUrl?: string) {
    this.baseUrl = baseUrl || process.env.API_BASE_URL || "http://localhost:5000";

    this.client = axios.create({
      baseURL: this.baseUrl,
      timeout: 10000,
      headers: {
        "Content-Type": "application/json",
      },
    });

    // Add request interceptor for retry logic
    this.client.interceptors.request.use(
      (config) => config,
      (error) => Promise.reject(error)
    );

    // Add response interceptor for retry + error handling
    this.client.interceptors.response.use(
      (response) => response,
      async (error: AxiosError<ApiError>) => {
        const originalRequest = error.config as typeof error.config & { _retryCount?: number };

        // Retry logic: up to 2 retries for network errors
        if (!error.response && originalRequest && !originalRequest._retryCount) {
          originalRequest._retryCount = 0;
        }

        if (
          !error.response &&
          originalRequest &&
          originalRequest._retryCount !== undefined &&
          originalRequest._retryCount < 2
        ) {
          originalRequest._retryCount += 1;
          const delay = Math.pow(2, originalRequest._retryCount) * 500; // exponential backoff: 1s, 2s
          await new Promise((resolve) => setTimeout(resolve, delay));
          return this.client(originalRequest);
        }

        // After retries exhausted, throw error
        if (error.response) {
          throw new ApiClientError(
            (error.response.data as ApiError)?.error || error.message,
            error.response.status,
            error.response.data as ApiError
          );
        } else if (error.request) {
          throw new ApiClientError(
            `无法连接到API服务器 (${this.baseUrl})，请确认服务已启动（已重试${originalRequest?._retryCount || 0}次）`,
            undefined,
            undefined
          );
        } else {
          throw new ApiClientError(error.message, undefined, undefined);
        }
      }
    );
  }

  /**
   * Get health check status
   */
  async getHealth(): Promise<HealthResponse> {
    const response = await this.client.get<HealthResponse>("/api/health");
    return response.data;
  }

  /**
   * Get alerts list with optional filtering
   */
  async getAlerts(params?: GetAlertsParams): Promise<AlertsResponse> {
    const queryParams: Record<string, string | number | undefined> = {};

    if (params?.threshold !== undefined) {
      queryParams.threshold = params.threshold;
    }
    if (params?.dept) {
      queryParams.dept = params.dept;
    }
    if (params?.windowMinutes !== undefined) {
      queryParams.window_minutes = params.windowMinutes;
    }
    if (params?.riskLevel) {
      queryParams.risk_level = params.riskLevel;
    }

    const response = await this.client.get<AlertsResponse>("/api/alerts", {
      params: queryParams,
    });
    return response.data;
  }

  /**
   * Get inference result for a specific exam
   */
  async getInferResult(examId: string): Promise<InferResult> {
    const response = await this.client.get<InferResult>(
      `/api/infer/${encodeURIComponent(examId)}`
    );
    return response.data;
  }

  /**
   * Get posterior probability curve for a specific exam
   */
  async getInferCurve(examId: string): Promise<InferCurveResponse> {
    const response = await this.client.get<InferCurveResponse>(
      `/api/infer/${encodeURIComponent(examId)}/curve`
    );
    return response.data;
  }

  /**
   * Get overview statistics
   */
  async getOverviewStats(): Promise<Stats> {
    const response = await this.client.get<Stats>("/api/stats/overview");
    return response.data;
  }

  /**
   * Get list of departments with alerts
   */
  async getDepartments(): Promise<string[]> {
    // First get all alerts to extract unique departments
    const alertsResponse = await this.getAlerts();
    const departments = new Set<string>();

    for (const alert of alertsResponse.alerts) {
      departments.add(alert.dept_name);
    }

    return Array.from(departments).sort();
  }

  /**
   * Get alerts for a specific patient
   */
  async getPatientAlerts(patientId: string): Promise<{
    patient_id: string;
    total: number;
    alerts: Alert[];
  }> {
    const response = await this.client.get<{
      patient_id: string;
      total: number;
      alerts: Alert[];
    }>(`/api/patient/${encodeURIComponent(patientId)}/alerts`);
    return response.data;
  }

  /**
   * Confirm an alert
   */
  async confirmAlert(examId: string): Promise<ConfirmResponse> {
    const response = await this.client.post<ConfirmResponse>(
      `/api/confirm/${encodeURIComponent(examId)}`
    );
    return response.data;
  }

  /**
   * Get statistics for a specific department
   */
  async getDepartmentStats(
    deptName: string
  ): Promise<Stats & { dept_name: string }> {
    const response = await this.client.get<Stats & { dept_name: string }>(
      `/api/departments/${encodeURIComponent(deptName)}`
    );
    return response.data;
  }

  /**
   * Get statistics for a specific exam type
   */
  async getExamTypeStats(
    examType: string
  ): Promise<Stats & { exam_type: string }> {
    const response = await this.client.get<Stats & { exam_type: string }>(
      `/api/exam-types/${encodeURIComponent(examType)}`
    );
    return response.data;
  }

  /**
   * Get prior distributions summary
   */
  async getPriorDistributions(): Promise<{
    priors: Record<string, unknown>;
  }> {
    const response = await this.client.get<{ priors: Record<string, unknown> }>(
      "/api/prior-distributions"
    );
    return response.data;
  }

  /**
   * Get the base URL
   */
  getBaseUrl(): string {
    return this.baseUrl;
  }
}

// Export default instance
export default ApiClient;
