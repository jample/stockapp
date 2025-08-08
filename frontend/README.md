# Stock Analytics Frontend

React-based frontend for the Stock Analytics Application with Express.js server and API proxy.

## Features

- React single-page application with React Router
- Express.js server with API proxy to Python backend
- Hot reloading development environment
- Docker containerization support
- Comprehensive error handling and logging
- Security middleware (Helmet, CORS)
- Integration and unit tests

## Development Setup

### Prerequisites

- Node.js 18+ 
- npm or yarn

### Installation

```bash
# Install dependencies
npm install

# Copy environment variables
cp .env.example .env

# Start development server
npm run dev
```

This will start:
- Express server on port 3000
- Webpack dev server on port 8080 (with hot reloading)

### Available Scripts

- `npm start` - Start production server
- `npm run dev` - Start development servers with hot reloading
- `npm run build` - Build for production
- `npm test` - Run unit tests
- `npm run test:integration` - Run integration tests

## Docker Development

### Development Environment

```bash
# Start development environment
docker-compose up frontend-dev

# Or build and run manually
docker build --target development -t stock-frontend-dev .
docker run -p 3000:3000 -p 8080:8080 -v $(pwd):/app stock-frontend-dev
```

### Production Environment

```bash
# Start production environment
docker-compose up frontend-prod

# Or build and run manually
docker build --target production -t stock-frontend-prod .
docker run -p 3000:3000 stock-frontend-prod
```

## Architecture

### Directory Structure

```
frontend/
├── src/
│   ├── components/          # React components
│   ├── styles/             # CSS files
│   └── index.js            # Application entry point
├── middleware/             # Express middleware
├── tests/                  # Test files
├── public/                 # Static assets
├── server.js              # Express server
├── webpack.config.js      # Webpack configuration
└── docker-compose.yml     # Docker services
```

### API Proxy

The Express server proxies API requests to the Python backend:

- Frontend: `http://localhost:3000`
- API Proxy: `http://localhost:3000/api/*` → `http://localhost:8000/api/*`
- Backend: `http://localhost:8000`

### Security Features

- Helmet.js for security headers
- CORS configuration
- Request logging and error handling
- Content Security Policy
- Rate limiting ready

## Testing

### Unit Tests

```bash
npm test
```

### Integration Tests

```bash
npm run test:integration
```

### Test Coverage

```bash
npm test -- --coverage
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `PORT` | Server port | `3000` |
| `NODE_ENV` | Environment | `development` |
| `API_BASE_URL` | Backend API URL | `http://localhost:8000` |

## Production Deployment

1. Build the application:
   ```bash
   npm run build
   ```

2. Start the production server:
   ```bash
   NODE_ENV=production npm start
   ```

3. Or use Docker:
   ```bash
   docker-compose up frontend-prod
   ```

## Health Check

The server provides a health check endpoint:

```bash
curl http://localhost:3000/health
```

Response:
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T00:00:00.000Z",
  "uptime": 123.456,
  "environment": "development"
}
```