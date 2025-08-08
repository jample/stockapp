const request = require('supertest');
const express = require('express');
const errorHandler = require('../middleware/errorHandler');
const requestLogger = require('../middleware/requestLogger');

describe('Middleware', () => {
  describe('Error Handler', () => {
    let app;

    beforeEach(() => {
      app = express();
      app.use(requestLogger);
      
      // Test route that throws an error
      app.get('/test-error', (req, res, next) => {
        const error = new Error('Test error');
        error.status = 400;
        error.code = 'TEST_ERROR';
        next(error);
      });

      // Test route for validation error
      app.get('/test-validation-error', (req, res, next) => {
        const error = new Error('Validation failed');
        error.name = 'ValidationError';
        next(error);
      });

      app.use(errorHandler);
    });

    it('should handle custom errors with status and code', async () => {
      const response = await request(app)
        .get('/test-error')
        .expect(400);

      expect(response.body).toHaveProperty('error');
      expect(response.body.error).toHaveProperty('code', 'TEST_ERROR');
      expect(response.body.error).toHaveProperty('message', 'Test error');
      expect(response.body.error).toHaveProperty('timestamp');
      expect(response.body.error).toHaveProperty('requestId');
    });

    it('should handle validation errors', async () => {
      const response = await request(app)
        .get('/test-validation-error')
        .expect(400);

      expect(response.body.error).toHaveProperty('code', 'VALIDATION_ERROR');
      expect(response.body.error).toHaveProperty('message', 'Invalid request data');
    });

    it('should include stack trace in development', async () => {
      process.env.NODE_ENV = 'development';
      
      const response = await request(app)
        .get('/test-error')
        .expect(400);

      expect(response.body.error).toHaveProperty('stack');
      
      delete process.env.NODE_ENV;
    });

    it('should not include stack trace in production', async () => {
      process.env.NODE_ENV = 'production';
      
      const response = await request(app)
        .get('/test-error')
        .expect(400);

      expect(response.body.error).not.toHaveProperty('stack');
      
      delete process.env.NODE_ENV;
    });
  });

  describe('Request Logger', () => {
    let app;
    let consoleSpy;

    beforeEach(() => {
      app = express();
      consoleSpy = jest.spyOn(console, 'log').mockImplementation(() => {});
      
      app.use(requestLogger);
      
      app.get('/test-log', (req, res) => {
        res.json({ message: 'success', requestId: req.id });
      });
    });

    afterEach(() => {
      consoleSpy.mockRestore();
    });

    it('should log requests and responses', async () => {
      const response = await request(app)
        .get('/test-log')
        .expect(200);

      expect(response.body).toHaveProperty('requestId');
      expect(consoleSpy).toHaveBeenCalledWith(
        expect.stringContaining('GET /test-log - Request ID:')
      );
    });

    it('should add request ID to request object', async () => {
      const response = await request(app)
        .get('/test-log')
        .expect(200);

      expect(response.body.requestId).toBeDefined();
      expect(typeof response.body.requestId).toBe('string');
    });
  });
});