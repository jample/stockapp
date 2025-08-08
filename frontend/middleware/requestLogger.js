const requestLogger = (req, res, next) => {
  const startTime = Date.now();
  
  // Generate unique request ID
  req.id = Math.random().toString(36).substring(2, 15) + 
           Math.random().toString(36).substring(2, 15);

  // Log request start
  console.log(`[${new Date().toISOString()}] ${req.method} ${req.url} - Request ID: ${req.id}`);
  
  // Override res.end to log response
  const originalEnd = res.end;
  res.end = function(chunk, encoding) {
    const duration = Date.now() - startTime;
    
    console.log(`[${new Date().toISOString()}] ${req.method} ${req.url} - ${res.statusCode} - ${duration}ms - Request ID: ${req.id}`);
    
    // Log additional details for errors
    if (res.statusCode >= 400) {
      console.error(`Error details - Request ID: ${req.id}`, {
        method: req.method,
        url: req.url,
        statusCode: res.statusCode,
        userAgent: req.get('User-Agent'),
        ip: req.ip,
        duration: `${duration}ms`
      });
    }
    
    originalEnd.call(this, chunk, encoding);
  };

  next();
};

module.exports = requestLogger;