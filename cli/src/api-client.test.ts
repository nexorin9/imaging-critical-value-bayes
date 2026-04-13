/**
 * Unit tests for API Client
 * Uses jest and nock to mock HTTP responses
 */

import nock from "nock";
import { ApiClient, ApiClientError } from "./api-client";

// Set up nock to mock axios requests
const API_BASE = "http://localhost:5000";

describe("ApiClient", () => {
  let client: ApiClient;

  beforeEach(() => {
    // Create a new client for each test
    client = new ApiClient(API_BASE);
    // Clean up any pending mocks
    nock.cleanAll();
  });

  afterEach(() => {
    // Ensure all mocks are used
    const activeMocks = nock.activeMocks();
    if (activeMocks.length > 0) {
      throw new Error(`Pending mocks: ${activeMocks.join(", ")}`);
    }
  });

  describe("getHealth", () => {
    it("should return health status", async () => {
      const healthResponse = {
        status: "ok",
        version: "1.0.0",
        timestamp: "2024-01-01T00:00:00.000Z",
      };

      nock(API_BASE).get("/api/health").reply(200, healthResponse);

      const result = await client.getHealth();

      expect(result.status).toBe("ok");
      expect(result.version).toBe("1.0.0");
      expect(result.timestamp).toBeDefined();
    });

    it("should throw ApiClientError on server error", async () => {
      nock(API_BASE).get("/api/health").reply(500, {
        error: "Internal server error",
        type: "InternalServerError",
      });

      await expect(client.getHealth()).rejects.toThrow(ApiClientError);
    });
  });

  describe("getAlerts", () => {
    it("should return alerts list", async () => {
      const alertsResponse = {
        total: 2,
        alerts: [
          {
            exam_id: "EXAM001",
            patient_id: "P001",
            exam_type: "CT",
            dept_name: "放射科",
            doctor_id: "D001",
            doctor_name: "张三",
            posterior_prob: 0.75,
            risk_level: "high",
            severity_score: 85.5,
            issued_at: "2024-01-01T10:00:00Z",
            elapsed_minutes: 45,
            message: "【CT】颅内出血危急值已发布45分钟未确认",
            alert_time: "2024-01-01T10:45:00Z",
            critical_value: "颅内出血",
            dept_priority: 3,
            exam_severity: 9,
            distribution: "exponential",
            confirmed_at: null,
          },
          {
            exam_id: "EXAM002",
            patient_id: "P002",
            exam_type: "超声",
            dept_name: "超声科",
            doctor_id: "D002",
            doctor_name: "李四",
            posterior_prob: 0.35,
            risk_level: "medium",
            severity_score: 55.0,
            issued_at: "2024-01-01T11:00:00Z",
            elapsed_minutes: 30,
            message: "【超声】主动脉夹层危急值已发布30分钟未确认",
            alert_time: "2024-01-01T11:30:00Z",
            critical_value: "主动脉夹层",
            dept_priority: 4,
            exam_severity: 8,
            distribution: "exponential",
            confirmed_at: null,
          },
        ],
      };

      nock(API_BASE).get("/api/alerts").reply(200, alertsResponse);

      const result = await client.getAlerts();

      expect(result.total).toBe(2);
      expect(result.alerts).toHaveLength(2);
      expect(result.alerts[0].exam_id).toBe("EXAM001");
      expect(result.alerts[0].risk_level).toBe("high");
    });

    it("should pass query parameters correctly", async () => {
      const alertsResponse = { total: 1, alerts: [] };

      nock(API_BASE)
        .get("/api/alerts")
        .query({
          threshold: "0.5",
          dept: "放射科",
          window_minutes: "30",
          risk_level: "high",
        })
        .reply(200, alertsResponse);

      const result = await client.getAlerts({
        threshold: 0.5,
        dept: "放射科",
        windowMinutes: 30,
        riskLevel: "high",
      });

      expect(result.total).toBe(1);
    });

    it("should handle empty alerts list", async () => {
      nock(API_BASE).get("/api/alerts").reply(200, { total: 0, alerts: [] });

      const result = await client.getAlerts();

      expect(result.total).toBe(0);
      expect(result.alerts).toHaveLength(0);
    });
  });

  describe("getInferResult", () => {
    it("should return inference result when found", async () => {
      const inferResponse = {
        found: true,
        result: {
          exam_id: "EXAM001",
          patient_id: "P001",
          exam_type: "CT",
          posterior_prob: 0.75,
          elapsed_minutes: 45,
        },
      };

      nock(API_BASE)
        .get("/api/infer/EXAM001")
        .reply(200, inferResponse);

      const result = await client.getInferResult("EXAM001");

      expect(result.found).toBe(true);
      expect(result.result?.exam_id).toBe("EXAM001");
    });

    it("should throw ApiClientError for missing exam", async () => {
      nock(API_BASE)
        .get("/api/infer/NONEXISTENT")
        .reply(404, {
          found: false,
          exam_id: "NONEXISTENT",
          message: "未找到该检查的推断结果",
        });

      await expect(client.getInferResult("NONEXISTENT")).rejects.toThrow(
        ApiClientError
      );
    });

    it("should handle URL encoding for special characters in exam ID", async () => {
      const inferResponse = { found: true, result: {} };

      nock(API_BASE)
        .get("/api/infer/EXAM%2F001")
        .reply(200, inferResponse);

      const result = await client.getInferResult("EXAM/001");

      expect(result.found).toBe(true);
    });
  });

  describe("getInferCurve", () => {
    it("should return posterior probability curve", async () => {
      const curveResponse = {
        found: true,
        exam_id: "EXAM001",
        current_elapsed: 45,
        current_prob: 0.75,
        curve: [
          { time_minutes: 0, prob: 0 },
          { time_minutes: 4.5, prob: 0.075 },
          { time_minutes: 9, prob: 0.15 },
          { time_minutes: 13.5, prob: 0.225 },
          { time_minutes: 18, prob: 0.3 },
          { time_minutes: 22.5, prob: 0.375 },
          { time_minutes: 27, prob: 0.45 },
          { time_minutes: 31.5, prob: 0.525 },
          { time_minutes: 36, prob: 0.6 },
          { time_minutes: 40.5, prob: 0.675 },
          { time_minutes: 45, prob: 0.75 },
        ],
      };

      nock(API_BASE)
        .get("/api/infer/EXAM001/curve")
        .reply(200, curveResponse);

      const result = await client.getInferCurve("EXAM001");

      expect(result.found).toBe(true);
      expect(result.curve).toHaveLength(11);
      expect(result.current_prob).toBe(0.75);
    });

    it("should throw ApiClientError for missing exam", async () => {
      nock(API_BASE)
        .get("/api/infer/NONEXISTENT/curve")
        .reply(404, {
          found: false,
          exam_id: "NONEXISTENT",
          message: "未找到该检查的推断结果",
        });

      await expect(client.getInferCurve("NONEXISTENT")).rejects.toThrow(
        ApiClientError
      );
    });
  });

  describe("getOverviewStats", () => {
    it("should return overview statistics", async () => {
      const statsResponse = {
        total: 15,
        risk_distribution: { low: 5, medium: 6, high: 3, critical: 1 },
        dept_distribution: { 放射科: 8, 超声科: 4, 心电图室: 3 },
        unhandled: 12,
        handled: 3,
        avg_score: 62.5,
        max_score: 95.0,
        total_inference_records: 100,
        total_unconfirmed: 15,
        total_confirmed: 3,
        generated_at: "2024-01-01T12:00:00Z",
      };

      nock(API_BASE).get("/api/stats/overview").reply(200, statsResponse);

      const result = await client.getOverviewStats();

      expect(result.total).toBe(15);
      expect(result.risk_distribution.high).toBe(3);
      expect(result.total_inference_records).toBe(100);
    });

    it("should handle empty stats", async () => {
      const statsResponse = {
        total: 0,
        risk_distribution: {},
        dept_distribution: {},
        unhandled: 0,
        handled: 0,
        avg_score: 0,
        max_score: 0,
      };

      nock(API_BASE).get("/api/stats/overview").reply(200, statsResponse);

      const result = await client.getOverviewStats();

      expect(result.total).toBe(0);
      expect(result.avg_score).toBe(0);
    });
  });

  describe("getDepartments", () => {
    it("should return unique department list", async () => {
      const alertsResponse = {
        total: 3,
        alerts: [
          { dept_name: "放射科" },
          { dept_name: "超声科" },
          { dept_name: "放射科" },
        ],
      };

      nock(API_BASE).get("/api/alerts").reply(200, alertsResponse);

      const result = await client.getDepartments();

      expect(result).toHaveLength(2);
      expect(result).toContain("放射科");
      expect(result).toContain("超声科");
    });

    it("should return empty array when no alerts", async () => {
      nock(API_BASE).get("/api/alerts").reply(200, { total: 0, alerts: [] });

      const result = await client.getDepartments();

      expect(result).toHaveLength(0);
    });
  });

  describe("confirmAlert", () => {
    it("should confirm an alert successfully", async () => {
      const confirmResponse = {
        success: true,
        exam_id: "EXAM001",
        confirmed_at: "2024-01-01T12:30:00Z",
        message: "告警已确认",
      };

      nock(API_BASE)
        .post("/api/confirm/EXAM001")
        .reply(200, confirmResponse);

      const result = await client.confirmAlert("EXAM001");

      expect(result.success).toBe(true);
      expect(result.exam_id).toBe("EXAM001");
      expect(result.confirmed_at).toBeDefined();
    });

    it("should handle URL encoding for special characters in exam ID", async () => {
      const confirmResponse = {
        success: true,
        exam_id: "EXAM/001",
        confirmed_at: "2024-01-01T12:30:00Z",
        message: "告警已确认",
      };

      nock(API_BASE)
        .post("/api/confirm/EXAM%2F001")
        .reply(200, confirmResponse);

      const result = await client.confirmAlert("EXAM/001");

      expect(result.success).toBe(true);
    });
  });

  describe("getPatientAlerts", () => {
    it("should return alerts for a specific patient", async () => {
      const patientResponse = {
        patient_id: "P001",
        total: 2,
        alerts: [
          {
            exam_id: "EXAM001",
            patient_id: "P001",
            exam_type: "CT",
            dept_name: "放射科",
            doctor_id: "D001",
            doctor_name: "张三",
            posterior_prob: 0.75,
            risk_level: "high",
            severity_score: 85.5,
            issued_at: "2024-01-01T10:00:00Z",
            elapsed_minutes: 45,
            message: "【CT】颅内出血危急值已发布45分钟未确认",
            alert_time: "2024-01-01T10:45:00Z",
            critical_value: "颅内出血",
            dept_priority: 3,
            exam_severity: 9,
            distribution: "exponential",
            confirmed_at: null,
          },
        ],
      };

      nock(API_BASE)
        .get("/api/patient/P001/alerts")
        .reply(200, patientResponse);

      const result = await client.getPatientAlerts("P001");

      expect(result.patient_id).toBe("P001");
      expect(result.total).toBe(2);
      expect(result.alerts).toHaveLength(1);
    });
  });

  describe("getDepartmentStats", () => {
    it("should return statistics for a specific department", async () => {
      const deptStatsResponse = {
        dept_name: "radiology",
        total: 8,
        risk_distribution: { low: 2, medium: 3, high: 2, critical: 1 },
        dept_distribution: { radiology: 8 },
        unhandled: 6,
        handled: 2,
        avg_score: 68.0,
        max_score: 92.5,
      };

      nock(API_BASE)
        .get("/api/departments/radiology")
        .reply(200, deptStatsResponse);

      const result = await client.getDepartmentStats("radiology");

      expect(result.dept_name).toBe("radiology");
      expect(result.total).toBe(8);
    });
  });

  describe("getExamTypeStats", () => {
    it("should return statistics for a specific exam type", async () => {
      const examTypeResponse = {
        exam_type: "CT",
        total: 5,
        risk_distribution: { low: 1, medium: 2, high: 2 },
        dept_distribution: { 放射科: 5 },
        unhandled: 4,
        handled: 1,
        avg_score: 70.0,
        max_score: 88.0,
      };

      nock(API_BASE)
        .get("/api/exam-types/CT")
        .reply(200, examTypeResponse);

      const result = await client.getExamTypeStats("CT");

      expect(result.exam_type).toBe("CT");
      expect(result.total).toBe(5);
    });
  });

  describe("getPriorDistributions", () => {
    it("should return prior distributions", async () => {
      const priorsResponse = {
        priors: {
          CT: {
            distribution: "exponential",
            params: { scale: 30, loc: 0 },
          },
          超声: {
            distribution: "lognormal",
            params: { shape: 0.5, loc: 0, scale: 25 },
          },
        },
      };

      nock(API_BASE)
        .get("/api/prior-distributions")
        .reply(200, priorsResponse);

      const result = await client.getPriorDistributions();

      expect(result.priors).toBeDefined();
      expect((result.priors as Record<string, unknown>).CT).toBeDefined();
    });
  });

  describe("error handling", () => {
    it("should throw ApiClientError when server is unreachable", async () => {
      // This tests the network error path - nock will fail to match
      nock(API_BASE).get("/api/health").replyWithError("Connection refused");

      await expect(client.getHealth()).rejects.toThrow(ApiClientError);
    });

    it("should include status code in ApiClientError", async () => {
      nock(API_BASE).get("/api/alerts").reply(403, {
        error: "Forbidden",
        type: "ForbiddenError",
      });

      try {
        await client.getAlerts();
        fail("Expected ApiClientError to be thrown");
      } catch (error) {
        expect(error).toBeInstanceOf(ApiClientError);
        expect((error as ApiClientError).statusCode).toBe(403);
      }
    });

    it("should throw ApiClientError on 404", async () => {
      nock(API_BASE).get("/api/infer/NOTFOUND").reply(404, {
        found: false,
        exam_id: "NOTFOUND",
        message: "Not found",
      });

      try {
        await client.getInferResult("NOTFOUND");
        fail("Expected ApiClientError to be thrown");
      } catch (error) {
        expect(error).toBeInstanceOf(ApiClientError);
        expect((error as ApiClientError).statusCode).toBe(404);
      }
    });
  });

  describe("getBaseUrl", () => {
    it("should return the base URL", () => {
      const customUrl = "http://custom:3000";
      const customClient = new ApiClient(customUrl);

      expect(customClient.getBaseUrl()).toBe(customUrl);
    });

    it("should use default URL when none provided", () => {
      const defaultClient = new ApiClient();

      expect(defaultClient.getBaseUrl()).toBe("http://localhost:5000");
    });
  });
});
