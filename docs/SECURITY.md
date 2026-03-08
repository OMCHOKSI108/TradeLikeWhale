# Security Policy

## Supported Versions

| Version | Supported          |
|---------|--------------------|
| 1.0.x   | :white_check_mark: |

## Reporting a Vulnerability

If you discover a security vulnerability, please report it privately before disclosing it publicly.

### How to Report

1. **Email**: security@tradelikewhale.com
2. **GitHub Security**: Use GitHub's private vulnerability reporting feature
3. **Include**: 
   - Detailed description of the vulnerability
   - Steps to reproduce
   - Potential impact
   - Any proof-of-concept code

### Response Time

- **Critical**: 24 hours
- **High**: 48 hours  
- **Medium**: 72 hours
- **Low**: 1 week

## Security Best Practices

### API Security
- Use JWT tokens for authentication
- Implement rate limiting
- Validate all input data
- Use HTTPS everywhere

### Trading Security
- Implement position size limits
- Set daily loss limits
- Monitor margin levels
- Emergency stop mechanisms

### Data Protection
- Encrypt sensitive data at rest
- Use environment variables for secrets
- Regular security audits
- Access logging and monitoring

## Known Security Considerations

### MetaTrader 5 Integration
- Ensure MT5 terminal security
- Use dedicated trading accounts
- Monitor API key usage
- Regular password rotation

### Database Security
- SQL injection prevention
- Access control implementation
- Regular backups
- Audit trail maintenance

## Security Features Implemented

- ✅ SQL injection protection
- ✅ Input validation and sanitization
- ✅ JWT authentication
- ✅ Rate limiting
- ✅ CORS configuration
- ✅ Environment variable usage
- ✅ Error handling without information leakage

## Security Updates

- Monitor dependencies for vulnerabilities
- Regular security patches
- Update third-party libraries
- Security testing in CI/CD pipeline

## Responsible Disclosure

We appreciate responsible disclosure and will:
- Acknowledge receipt within 24 hours
- Provide detailed response within policy timeframe
- Credit researchers in our security acknowledgments
- Work with researchers on coordinated disclosure
