const request = require('supertest');
const app = require('../../server');

describe('Integration: Routing', () => {
  describe('SPA Routing', () => {
    it('should serve React app for all non-API routes', async () => {
      const routes = [
        '/',
        '/dashboard/AAPL',
        '/kpi/GOOGL',
        '/some/nested/route'
      ];

      for (const route of routes) {
        const response = await request(app)
          .get(route)
          .expect(200);

        expect(response.headers['content-type']).toMatch(/text\/html/);
        expect(response.text).toContain('<div id="root"></div>');
      }
    });
  });

  describe('API Routing', () => {
    it('should proxy API routes to backend', async () => {
      const apiRoutes = [
        '/api/stocks/search',
        '/api/stocks/AAPL/data',
        '/api/analytics/AAPL/kpi'
      ];

      for (const route of apiRoutes) {
        const response = await request(app)
          .get(route);

        // Should either proxy successfully or return proxy error
        expect([200, 500]).toContain(response.status);
        
        if (response.status === 500) {
          expect(response.body).toHaveProperty('error');
          expect(response.body.error.code).toBe('PROXY_ERROR');
        }
      }
    });
  });

  describe('Static Assets', () => {
    it('should handle requests for static assets', async () => {
      // These will return 404 in test since we don't have actual assets
      const assetRoutes = [
        '/favicon.ico',
        '/static/js/main.js',
        '/static/css/main.css'
      ];

      for (const route of assetRoutes) {
        const response = await request(app)
          .get(route);

        // Should either serve the asset or return HTML (SPA fallback)
        expect([200, 404]).toContain(response.status);
      }
    });
  });
});