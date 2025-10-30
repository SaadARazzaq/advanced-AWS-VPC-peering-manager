#!/usr/bin/env python3
"""
Advanced AWS VPC Peering Connector

A comprehensive solution for managing VPC peering connections across multiple AWS accounts and regions.
Supports automatic route table updates, security group coordination, and comprehensive error handling.
"""

import boto3
import botocore
import yaml
import json
import logging
import sys
import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum
import argparse
from pathlib import Path


class PeeringStatus(Enum):
    PENDING_ACCEPTANCE = "pending-acceptance"
    ACTIVE = "active"
    FAILED = "failed"
    DELETED = "deleted"


@dataclass
class VPCConfig:
    profile: str
    vpc_id: str
    account_id: str
    region: str
    route_tables: List[str]
    security_groups: List[str] = None

    def __post_init__(self):
        if self.security_groups is None:
            self.security_groups = []


@dataclass
class PeeringConnection:
    connection_id: str
    requester_vpc: VPCConfig
    accepter_vpc: VPCConfig
    status: PeeringStatus
    tags: Dict[str, str]


class VPCPeeringManager:
    """Advanced VPC Peering Manager with comprehensive features"""
    
    def __init__(self, config_path: str, dry_run: bool = False, log_level: str = "INFO"):
        self.config_path = config_path
        self.dry_run = dry_run
        self.logger = self._setup_logging(log_level)
        self.config = self._load_config()
        self.existing_peerings = {}
        
    def _setup_logging(self, log_level: str) -> logging.Logger:
        """Setup comprehensive logging"""
        logger = logging.getLogger('vpc_peering_manager')
        logger.setLevel(getattr(logging, log_level.upper()))
        
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        ch = logging.StreamHandler()
        ch.setFormatter(formatter)
        logger.addHandler(ch)
        
        fh = logging.FileHandler('vpc_peering.log')
        fh.setFormatter(formatter)
        logger.addHandler(fh)
        
        return logger
    
    def _load_config(self) -> Dict[str, Any]:
        """Load and validate configuration"""
        try:
            with open(self.config_path, 'r') as file:
                config = yaml.safe_load(file)
            
            # Validate required sections
            required_sections = ['peerings', 'global_settings']
            for section in required_sections:
                if section not in config:
                    raise ValueError(f"Missing required section: {section}")
            
            return config
            
        except FileNotFoundError:
            self.logger.error(f"Configuration file not found: {self.config_path}")
            sys.exit(1)
        except yaml.YAMLError as e:
            self.logger.error(f"Invalid YAML in configuration file: {e}")
            sys.exit(1)
    
    def _get_boto3_session(self, profile: str, region: str) -> boto3.Session:
        """Create boto3 session with error handling"""
        try:
            session = boto3.Session(profile_name=profile, region_name=region)
            
            # Test credentials
            sts = session.client('sts')
            sts.get_caller_identity()
            
            return session
            
        except botocore.exceptions.ClientError as e:
            self.logger.error(f"AWS authentication failed for profile {profile}: {e}")
            raise
        except botocore.exceptions.ProfileNotFound:
            self.logger.error(f"AWS profile not found: {profile}")
            raise
    
    def _get_vpc_details(self, session: boto3.Session, vpc_id: str) -> Dict[str, Any]:
        """Get comprehensive VPC details"""
        ec2 = session.resource('ec2')
        vpc = ec2.Vpc(vpc_id)
        
        details = {
            'vpc_id': vpc_id,
            'cidr_block': vpc.cidr_block,
            'cidr_block_associations': [c['CidrBlock'] for c in vpc.cidr_block_associations],
            'is_default': vpc.is_default,
            'tags': {tag['Key']: tag['Value'] for tag in vpc.tags} if vpc.tags else {}
        }
        
        # Get VPC name from tags
        details['name'] = details['tags'].get('Name', 'Unknown')
        
        return details
    
    def _check_cidr_overlap(self, cidr1: str, cidr2: str) -> bool:
        """Check if two CIDR blocks overlap"""
        self.logger.warning("CIDR overlap check is simplified - implement proper IP range checking")
        return cidr1 == cidr2
    
    def _create_peering_connection(self, requester: VPCConfig, accepter: VPCConfig) -> Optional[str]:
        """Create VPC peering connection"""
        try:
            requester_session = self._get_boto3_session(requester.profile, requester.region)
            accepter_session = self._get_boto3_session(accepter.profile, accepter.region)
            
            requester_client = requester_session.client('ec2')
            accepter_client = accepter_session.client('ec2')
            
            # Get VPC details for validation
            requester_vpc_details = self._get_vpc_details(requester_session, requester.vpc_id)
            accepter_vpc_details = self._get_vpc_details(accepter_session, accepter.vpc_id)
            
            # Check for CIDR overlap
            for req_cidr in requester_vpc_details['cidr_block_associations']:
                for acc_cidr in accepter_vpc_details['cidr_block_associations']:
                    if self._check_cidr_overlap(req_cidr, acc_cidr):
                        self.logger.error(f"CIDR overlap detected between {req_cidr} and {acc_cidr}")
                        return None
            
            self.logger.info(f"Creating peering: {requester_vpc_details['name']} -> {accepter_vpc_details['name']}")
            
            if self.dry_run:
                self.logger.info("DRY RUN - Would create peering connection")
                return "dry-run-connection-id"
            
            # Create peering connection
            response = requester_client.create_vpc_peering_connection(
                VpcId=requester.vpc_id,
                PeerVpcId=accepter.vpc_id,
                PeerOwnerId=accepter.account_id,
                PeerRegion=accepter.region if accepter.region != requester.region else None
            )
            
            connection_id = response['VpcPeeringConnection']['VpcPeeringConnectionId']
            
            # Add descriptive tags
            peering_name = f"{requester_vpc_details['name']}-{accepter_vpc_details['name']}-peering"
            tags = [
                {'Key': 'Name', 'Value': peering_name},
                {'Key': 'RequesterVPC', 'Value': requester_vpc_details['name']},
                {'Key': 'AccepterVPC', 'Value': accepter_vpc_details['name']},
                {'Key': 'ManagedBy', 'Value': 'vpc-peering-manager'},
                {'Key': 'CreatedAt', 'Value': time.strftime('%Y-%m-%d')}
            ]
            
            requester_client.create_tags(Resources=[connection_id], Tags=tags)
            
            self.logger.info(f"Created peering connection: {connection_id}")
            return connection_id
            
        except botocore.exceptions.ClientError as e:
            self.logger.error(f"Failed to create peering connection: {e}")
            return None
    
    def _accept_peering_connection(self, accepter: VPCConfig, connection_id: str) -> bool:
        """Accept VPC peering connection"""
        try:
            accepter_session = self._get_boto3_session(accepter.profile, accepter.region)
            accepter_client = accepter_session.client('ec2')
            
            self.logger.info(f"Accepting peering connection: {connection_id}")
            
            if self.dry_run:
                self.logger.info("DRY RUN - Would accept peering connection")
                return True
            
            response = accepter_client.accept_vpc_peering_connection(
                VpcPeeringConnectionId=connection_id
            )
            
            status = response['VpcPeeringConnection']['Status']['Code']
            if status == 'active':
                self.logger.info(f"Peering connection {connection_id} accepted successfully")
                return True
            else:
                self.logger.warning(f"Peering connection in unexpected state: {status}")
                return False
                
        except botocore.exceptions.ClientError as e:
            self.logger.error(f"Failed to accept peering connection: {e}")
            return False
    
    def _update_route_tables(self, vpc_config: VPCConfig, target_cidr: str, connection_id: str) -> bool:
        """Update route tables with peering route"""
        try:
            session = self._get_boto3_session(vpc_config.profile, vpc_config.region)
            ec2_resource = session.resource('ec2')
            
            success_count = 0
            for route_table_id in vpc_config.route_tables:
                try:
                    route_table = ec2_resource.RouteTable(route_table_id)
                    
                    if self.dry_run:
                        self.logger.info(f"DRY RUN - Would add route to {route_table_id}")
                        success_count += 1
                        continue
                    
                    route_table.create_route(
                        DestinationCidrBlock=target_cidr,
                        VpcPeeringConnectionId=connection_id
                    )
                    
                    self.logger.info(f"Updated route table: {route_table_id} with route to {target_cidr}")
                    success_count += 1
                    
                except botocore.exceptions.ClientError as e:
                    if e.response['Error']['Code'] == 'RouteAlreadyExists':
                        self.logger.warning(f"Route already exists in {route_table_id}")
                        success_count += 1
                    else:
                        self.logger.error(f"Failed to update route table {route_table_id}: {e}")
            
            return success_count == len(vpc_config.route_tables)
            
        except Exception as e:
            self.logger.error(f"Failed to update route tables: {e}")
            return False
    
    def _update_security_groups(self, vpc_config: VPCConfig, peer_cidr: str) -> bool:
        """Update security groups to allow traffic from peer VPC"""
        try:
            session = self._get_boto3_session(vpc_config.profile, vpc_config.region)
            ec2_client = session.client('ec2')
            
            for sg_id in vpc_config.security_groups:
                try:
                    # Add ingress rule for peer VPC
                    ec2_client.authorize_security_group_ingress(
                        GroupId=sg_id,
                        IpPermissions=[
                            {
                                'IpProtocol': '-1',  # All protocols
                                'FromPort': -1,
                                'ToPort': -1,
                                'IpRanges': [
                                    {
                                        'CidrIp': peer_cidr,
                                        'Description': f'VPC Peering from {peer_cidr}'
                                    }
                                ]
                            }
                        ]
                    )
                    self.logger.info(f"Updated security group {sg_id} to allow traffic from {peer_cidr}")
                    
                except botocore.exceptions.ClientError as e:
                    if e.response['Error']['Code'] == 'InvalidPermission.Duplicate':
                        self.logger.warning(f"Security group rule already exists in {sg_id}")
                    else:
                        self.logger.error(f"Failed to update security group {sg_id}: {e}")
                        return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to update security groups: {e}")
            return False
    
    def _get_existing_peering_connections(self, vpc_config: VPCConfig) -> List[Dict[str, Any]]:
        """Get existing peering connections for a VPC"""
        try:
            session = self._get_boto3_session(vpc_config.profile, vpc_config.region)
            ec2_client = session.client('ec2')
            
            response = ec2_client.describe_vpc_peering_connections(
                Filters=[
                    {
                        'Name': 'requester-vpc-info.vpc-id',
                        'Values': [vpc_config.vpc_id]
                    }
                ]
            )
            
            # Also get connections where this VPC is the accepter
            response_accepter = ec2_client.describe_vpc_peering_connections(
                Filters=[
                    {
                        'Name': 'accepter-vpc-info.vpc-id',
                        'Values': [vpc_config.vpc_id]
                    }
                ]
            )
            
            all_connections = response['VpcPeeringConnections'] + response_accepter['VpcPeeringConnections']
            return all_connections
            
        except botocore.exceptions.ClientError as e:
            self.logger.error(f"Failed to get existing peering connections: {e}")
            return []
    
    def validate_configuration(self) -> bool:
        """Validate the entire configuration"""
        self.logger.info("Validating configuration...")
        
        try:
            for peering in self.config['peerings']:
                requester = VPCConfig(**peering['requester'])
                for accepter_config in peering['accepters']:
                    accepter = VPCConfig(**accepter_config)
                    
                    # Validate sessions and VPCs exist
                    for vpc_config in [requester, accepter]:
                        session = self._get_boto3_session(vpc_config.profile, vpc_config.region)
                        vpc_details = self._get_vpc_details(session, vpc_config.vpc_id)
                        
                        # Validate route tables exist
                        ec2_resource = session.resource('ec2')
                        for rt_id in vpc_config.route_tables:
                            try:
                                rt = ec2_resource.RouteTable(rt_id)
                                if rt.vpc_id != vpc_config.vpc_id:
                                    self.logger.warning(f"Route table {rt_id} not in VPC {vpc_config.vpc_id}")
                            except botocore.exceptions.ClientError:
                                self.logger.error(f"Route table not found: {rt_id}")
                                return False
            
            self.logger.info("Configuration validation successful")
            return True
            
        except Exception as e:
            self.logger.error(f"Configuration validation failed: {e}")
            return False
    
    def create_peering_connections(self) -> Dict[str, Any]:
        """Create all configured peering connections"""
        results = {
            'successful': [],
            'failed': [],
            'skipped': []
        }
        
        if not self.validate_configuration():
            self.logger.error("Configuration validation failed. Aborting.")
            return results
        
        for peering in self.config['peerings']:
            requester = VPCConfig(**peering['requester'])
            
            for accepter_config in peering['accepters']:
                accepter = VPCConfig(**accepter_config)
                
                # Check if peering already exists
                existing_peerings = self._get_existing_peering_connections(requester)
                existing_connection = None
                
                for conn in existing_peerings:
                    if (conn['AccepterVpcInfo']['VpcId'] == accepter.vpc_id and 
                        conn['RequesterVpcInfo']['VpcId'] == requester.vpc_id):
                        existing_connection = conn
                        break
                
                if existing_connection:
                    status = existing_connection['Status']['Code']
                    if status == 'active':
                        self.logger.info(f"Peering already active: {existing_connection['VpcPeeringConnectionId']}")
                        results['skipped'].append({
                            'requester': requester,
                            'accepter': accepter,
                            'connection_id': existing_connection['VpcPeeringConnectionId'],
                            'reason': 'Already exists and active'
                        })
                        continue
                    elif status == 'pending-acceptance':
                        self.logger.info(f"Peering pending acceptance: {existing_connection['VpcPeeringConnectionId']}")
                        # Continue with acceptance process
                        connection_id = existing_connection['VpcPeeringConnectionId']
                    else:
                        self.logger.warning(f"Existing peering in state {status}: {existing_connection['VpcPeeringConnectionId']}")
                        results['skipped'].append({
                            'requester': requester,
                            'accepter': accepter,
                            'connection_id': existing_connection['VpcPeeringConnectionId'],
                            'reason': f'Existing connection in state: {status}'
                        })
                        continue
                else:
                    # Create new peering connection
                    connection_id = self._create_peering_connection(requester, accepter)
                    if not connection_id:
                        results['failed'].append({
                            'requester': requester,
                            'accepter': accepter,
                            'reason': 'Failed to create peering connection'
                        })
                        continue
                
                # Accept peering connection
                if not self._accept_peering_connection(accepter, connection_id):
                    results['failed'].append({
                        'requester': requester,
                        'accepter': accepter,
                        'connection_id': connection_id,
                        'reason': 'Failed to accept peering connection'
                    })
                    continue
                
                # Get VPC CIDR blocks for route table updates
                requester_session = self._get_boto3_session(requester.profile, requester.region)
                accepter_session = self._get_boto3_session(accepter.profile, accepter.region)
                
                requester_vpc_details = self._get_vpc_details(requester_session, requester.vpc_id)
                accepter_vpc_details = self._get_vpc_details(accepter_session, accepter.vpc_id)
                
                # Update route tables
                if not self._update_route_tables(requester, accepter_vpc_details['cidr_block'], connection_id):
                    self.logger.error(f"Failed to update requester route tables for {connection_id}")
                
                if not self._update_route_tables(accepter, requester_vpc_details['cidr_block'], connection_id):
                    self.logger.error(f"Failed to update accepter route tables for {connection_id}")
                
                # Update security groups if configured
                if requester.security_groups:
                    self._update_security_groups(requester, accepter_vpc_details['cidr_block'])
                
                if accepter.security_groups:
                    self._update_security_groups(accepter, requester_vpc_details['cidr_block'])
                
                results['successful'].append({
                    'requester': requester,
                    'accepter': accepter,
                    'connection_id': connection_id
                })
        
        self._generate_report(results)
        return results
    
    def _generate_report(self, results: Dict[str, Any]) -> None:
        """Generate a comprehensive report"""
        report = {
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'dry_run': self.dry_run,
            'results': results
        }
        
        report_file = f"vpc_peering_report_{int(time.time())}.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        self.logger.info(f"Detailed report saved to: {report_file}")
        
        print("\n" + "="*50)
        print("VPC Peering Operation Summary")
        print("="*50)
        print(f"Successful: {len(results['successful'])}")
        print(f"Failed: {len(results['failed'])}")
        print(f"Skipped: {len(results['skipped'])}")
        print("="*50)


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Advanced AWS VPC Peering Manager')
    parser.add_argument('--config', '-c', default='config.yml', 
                       help='Path to configuration file (default: config.yml)')
    parser.add_argument('--dry-run', action='store_true',
                       help='Perform a dry run without making changes')
    parser.add_argument('--log-level', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                       default='INFO', help='Set logging level')
    parser.add_argument('--validate-only', action='store_true',
                       help='Only validate configuration without making changes')
    
    args = parser.parse_args()
    
    if not Path(args.config).exists():
        print(f"Error: Configuration file not found: {args.config}")
        sys.exit(1)
    
    manager = VPCPeeringManager(
        config_path=args.config,
        dry_run=args.dry_run,
        log_level=args.log_level
    )
    
    if args.validate_only:
        if manager.validate_configuration():
            print("✅ Configuration validation successful!")
            sys.exit(0)
        else:
            print("❌ Configuration validation failed!")
            sys.exit(1)
    
    results = manager.create_peering_connections()
    
    if results['failed']:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == '__main__':
    main()
