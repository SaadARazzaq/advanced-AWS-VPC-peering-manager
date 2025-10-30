# Advanced AWS VPC Peering Manager

A comprehensive, production-ready solution for managing AWS VPC Peering connections across multiple accounts and regions.

<img width="451" height="223" alt="image" src="https://github.com/user-attachments/assets/4608f73e-e93a-475e-8795-1b68d9e3cdba" />


## Features

### Core Capabilities
- **Multi-account VPC Peering**: Create peering connections across different AWS accounts
- **Cross-region Support**: Establish peering connections across AWS regions
- **Automated Routing**: Automatic route table updates for seamless connectivity
- **Security Group Coordination**: Optional security group rule management
- **Comprehensive Validation**: Pre-flight checks and configuration validation

### Advanced Features
- **Dry-run Mode**: Test configurations without making changes
- **Comprehensive Logging**: Detailed operation logs and audit trails
- **Configuration Validation**: YAML configuration validation and error checking
- **Existing Connection Detection**: Smart handling of pre-existing peering connections
- **CIDR Overlap Detection**: Prevent configuration errors with CIDR validation
- **Detailed Reporting**: JSON reports with operation summaries

## 📋 Table of Contents

- Installation
- Quick Start
- Configuration
- Usage
- Examples
- Architecture
- Troubleshooting
- Security
- Contributing

## 🛠 Installation

### Prerequisites
- Python 3.7+
- AWS CLI configured with appropriate profiles
- IAM permissions for VPC peering operations

### Installation Steps

1. **Clone the repository**:
```bash
git clone https://github.com/saadarazzaq/advanced-AWS-VPC-peering-manager.git
cd advanced-AWS-VPC-peering-manager
```

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

3. **Configure AWS profiles**:
Ensure your AWS CLI profiles are configured for all target accounts:
```bash
aws configure --profile production
aws configure --profile development
```

## Quick Start

1. **Validate configuration**:
```bash
python src.py --validate-only --config config.yml
```

2. **Dry run** (test without changes):
```bash
python src.py --dry-run --config config.yml
```

3. **Execute**:
```bash
python src.py --config config.yml
```

## Configuration

### IAM Permissions

#### Requester Account Permissions:
```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "ec2:CreateVpcPeeringConnection",
                "ec2:CreateTags",
                "ec2:DescribeVpcPeeringConnections",
                "ec2:CreateRoute",
                "ec2:DescribeRouteTables",
                "ec2:AuthorizeSecurityGroupIngress",
                "ec2:DescribeSecurityGroups",
                "ec2:DescribeVpcs"
            ],
            "Resource": "*"
        }
    ]
}
```

#### Accepter Account Permissions:
```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "ec2:AcceptVpcPeeringConnection",
                "ec2:CreateTags",
                "ec2:DescribeVpcPeeringConnections",
                "ec2:CreateRoute",
                "ec2:DescribeRouteTables",
                "ec2:AuthorizeSecurityGroupIngress",
                "ec2:DescribeSecurityGroups",
                "ec2:DescribeVpcs"
            ],
            "Resource": "*"
        }
    ]
}
```

## Architecture

### Component Diagram
```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Configuration │    │ VPC Peering      │    │   AWS Resources │
│     (YAML)      │───▶│    Manager       │───▶│                 │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                              │
                              ▼
┌─────────────────┐    ┌──────────────────┐
│   Logging &     │    │   Reports &      │
│   Monitoring    │    │   Analytics      │
└─────────────────┘    └──────────────────┘
```

### Workflow
1. **Configuration Loading**: Load and validate YAML configuration
2. **Pre-flight Checks**: Validate AWS credentials, VPC existence, CIDR ranges
3. **Peering Creation**: Create VPC peering connection
4. **Connection Acceptance**: Accept peering connection in target account
5. **Route Table Updates**: Update route tables in both VPCs
6. **Security Group Updates**: (Optional) Update security group rules
7. **Reporting**: Generate comprehensive operation report

## Command Line Options

| Option | Description | Default |
|--------|-------------|---------|
| `--config, -c` | Path to configuration file | `config.yml` |
| `--dry-run` | Perform dry run without changes | `False` |
| `--log-level` | Set logging level (DEBUG, INFO, WARNING, ERROR) | `INFO` |
| `--validate-only` | Only validate configuration | `False` |

## Monitoring and Reporting

### Log Files
- Application logs: `vpc_peering.log`
- Operation reports: `vpc_peering_report_<timestamp>.json`

### Sample Report
```json
{
  "timestamp": "2024-01-15 10:30:00",
  "dry_run": false,
  "results": {
    "successful": [
      {
        "requester": {
          "vpc_id": "vpc-12345678",
          "profile": "production"
        },
        "accepter": {
          "vpc_id": "vpc-87654321", 
          "profile": "development"
        },
        "connection_id": "pcx-1234567890abcdef0"
      }
    ],
    "failed": [],
    "skipped": []
  }
}
```

## Troubleshooting

### Common Issues

#### 1. Authentication Errors
**Problem**: AWS credentials not found or invalid
**Solution**: Verify AWS CLI profiles are configured correctly
```bash
aws sts get-caller-identity --profile production
```

#### 2. VPC Not Found
**Problem**: VPC ID doesn't exist in specified region
**Solution**: Verify VPC ID and region in configuration

#### 3. CIDR Overlap
**Problem**: VPC CIDR blocks overlap
**Solution**: Ensure unique CIDR blocks for all peered VPCs

#### 4. Permission Denied
**Problem**: Insufficient IAM permissions
**Solution**: Review and update IAM policies as shown above

### Debug Mode
Enable debug logging for detailed troubleshooting:
```bash
python src.py --config config.yml --log-level DEBUG
```

## 🔒 Security

### Best Practices
1. **Least Privilege**: Use minimal required IAM permissions
2. **Resource Tagging**: All resources are tagged for identification
3. **Audit Logging**: Comprehensive operation logging
4. **Configuration Validation**: Pre-execution validation prevents errors

### Security Considerations
- VPC peering does not provide encryption; consider VPN or Direct Connect for sensitive data
- Regularly review and update security group rules
- Monitor peering connections for unexpected traffic patterns

## Acknowledgments

- AWS VPC Peering Documentation
- boto3 library maintainers
- Contributors and testers


---

<br>

<h2 align="center">✨ Author</h2>

<p align="center">
  <b>Saad Abdur Razzaq</b><br>
  <i>Machine Learning Engineer | Effixly AI</i>
</p>

<p align="center">
  <a href="https://www.linkedin.com/in/saadarazzaq" target="_blank">
    <img src="https://img.shields.io/badge/LinkedIn-0077B5?style=for-the-badge&logo=linkedin&logoColor=white" alt="LinkedIn">
  </a>
  <a href="mailto:sabdurrazzaq124@gmail.com">
    <img src="https://img.shields.io/badge/Email-D14836?style=for-the-badge&logo=gmail&logoColor=white" alt="Email">
  </a>
  <a href="https://saadarazzaq.dev" target="_blank">
    <img src="https://img.shields.io/badge/Website-000000?style=for-the-badge&logo=google-chrome&logoColor=white" alt="Website">
  </a>
  <a href="https://github.com/saadabdurrazzaq" target="_blank">
    <img src="https://img.shields.io/badge/GitHub-100000?style=for-the-badge&logo=github&logoColor=white" alt="GitHub">
  </a>
</p>

<br>

---

<div align="center">

### ⭐ Don't forget to star this repository if you find it helpful!

</div>
