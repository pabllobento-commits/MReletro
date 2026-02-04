#!/usr/bin/env python3
"""
Backend API Testing for EletroTrack Project Control System
Tests all API endpoints with proper authentication and role-based access
"""

import requests
import sys
import json
from datetime import datetime
from pathlib import Path

class EletroTrackAPITester:
    def __init__(self, base_url="https://eletrotrack.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tokens = {}
        self.users = {}
        self.test_data = {}
        self.tests_run = 0
        self.tests_passed = 0
        self.failed_tests = []

    def log_result(self, test_name, success, details=""):
        """Log test results"""
        self.tests_run += 1
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {test_name}")
        if details:
            print(f"    {details}")
        if success:
            self.tests_passed += 1
        else:
            self.failed_tests.append(f"{test_name}: {details}")

    def make_request(self, method, endpoint, data=None, token=None, files=None):
        """Make HTTP request with proper headers"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        
        if token:
            headers['Authorization'] = f'Bearer {token}'
        
        if files:
            # Remove Content-Type for file uploads
            headers.pop('Content-Type', None)
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers)
            elif method == 'POST':
                if files:
                    response = requests.post(url, data=data, files=files, headers=headers)
                else:
                    response = requests.post(url, json=data, headers=headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers)
            
            return response
        except Exception as e:
            print(f"Request error: {str(e)}")
            return None

    def test_login(self, username, password, role_name):
        """Test login and store token"""
        print(f"\n🔐 Testing login for {role_name} ({username})")
        
        response = self.make_request('POST', 'auth/login', {
            'username': username,
            'password': password
        })
        
        if response and response.status_code == 200:
            data = response.json()
            self.tokens[role_name] = data['access_token']
            self.users[role_name] = data['user']
            self.log_result(f"Login {role_name}", True, f"Token received, user: {data['user']['name']}")
            return True
        else:
            error_msg = response.json().get('detail', 'Unknown error') if response else 'No response'
            self.log_result(f"Login {role_name}", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
            return False

    def test_auth_me(self, role_name):
        """Test /auth/me endpoint"""
        print(f"\n👤 Testing auth/me for {role_name}")
        
        response = self.make_request('GET', 'auth/me', token=self.tokens.get(role_name))
        
        if response and response.status_code == 200:
            user_data = response.json()
            self.log_result(f"Auth/me {role_name}", True, f"User: {user_data['name']} ({user_data['role']})")
            return True
        else:
            error_msg = response.json().get('detail', 'Unknown error') if response else 'No response'
            self.log_result(f"Auth/me {role_name}", False, f"Status: {response.status_code if response else 'None'}")
            return False

    def test_users_endpoints(self):
        """Test user management endpoints"""
        print(f"\n👥 Testing Users Endpoints")
        
        # Test get users (all roles should be able to access)
        for role in ['admin', 'engenheiro', 'projetista']:
            if role in self.tokens:
                response = self.make_request('GET', 'users', token=self.tokens[role])
                if response and response.status_code == 200:
                    users = response.json()
                    self.log_result(f"Get users as {role}", True, f"Found {len(users)} users")
                else:
                    self.log_result(f"Get users as {role}", False, f"Status: {response.status_code if response else 'None'}")

        # Test user creation (admin only)
        if 'admin' in self.tokens:
            test_user_data = {
                "username": f"test_user_{datetime.now().strftime('%H%M%S')}",
                "name": "Test User",
                "password": "testpass123",
                "role": "outros"
            }
            
            response = self.make_request('POST', 'auth/register', test_user_data, token=self.tokens['admin'])
            if response and response.status_code == 200:
                created_user = response.json()
                self.test_data['created_user_id'] = created_user['id']
                self.log_result("Create user (admin)", True, f"Created user: {created_user['name']}")
            else:
                error_msg = response.json().get('detail', 'Unknown error') if response else 'No response'
                self.log_result("Create user (admin)", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")

    def test_stages_endpoints(self):
        """Test stages management endpoints"""
        print(f"\n📋 Testing Stages Endpoints")
        
        # Test get stages (all authenticated users)
        for role in ['admin', 'engenheiro', 'projetista']:
            if role in self.tokens:
                response = self.make_request('GET', 'stages', token=self.tokens[role])
                if response and response.status_code == 200:
                    stages = response.json()
                    self.log_result(f"Get stages as {role}", True, f"Found {len(stages)} stages")
                    if role == 'admin' and stages:
                        self.test_data['stages'] = stages
                else:
                    self.log_result(f"Get stages as {role}", False, f"Status: {response.status_code if response else 'None'}")

        # Test stage creation (admin only)
        if 'admin' in self.tokens:
            test_stage_data = {
                "name": f"Test Stage {datetime.now().strftime('%H%M%S')}",
                "order": 99,
                "description": "Test stage for API testing",
                "required_documents": []
            }
            
            response = self.make_request('POST', 'stages', test_stage_data, token=self.tokens['admin'])
            if response and response.status_code == 200:
                created_stage = response.json()
                self.test_data['created_stage_id'] = created_stage['id']
                self.log_result("Create stage (admin)", True, f"Created stage: {created_stage['name']}")
            else:
                error_msg = response.json().get('detail', 'Unknown error') if response else 'No response'
                self.log_result("Create stage (admin)", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")

    def test_projects_endpoints(self):
        """Test project management endpoints"""
        print(f"\n📁 Testing Projects Endpoints")
        
        # Test get projects (all authenticated users)
        for role in ['admin', 'engenheiro', 'projetista']:
            if role in self.tokens:
                response = self.make_request('GET', 'projects', token=self.tokens[role])
                if response and response.status_code == 200:
                    projects = response.json()
                    self.log_result(f"Get projects as {role}", True, f"Found {len(projects)} projects")
                else:
                    self.log_result(f"Get projects as {role}", False, f"Status: {response.status_code if response else 'None'}")

        # Test project creation (admin/engenheiro only)
        for role in ['admin', 'engenheiro']:
            if role in self.tokens:
                test_project_data = {
                    "name": f"Test Project {role} {datetime.now().strftime('%H%M%S')}",
                    "proprietario": "Test Proprietário Ltda",
                    "empreiteira": "Test Empreiteira SA",
                    "cidade": "São Paulo",
                    "concessionaria": "Enel",
                    "tipo_projeto": "Rede de Distribuição",
                    "description": f"Test project created by {role}",
                    "responsible_id": self.users[role]['id'],
                    "current_stage_index": 0
                }
                
                response = self.make_request('POST', 'projects', test_project_data, token=self.tokens[role])
                if response and response.status_code == 200:
                    created_project = response.json()
                    self.test_data[f'created_project_{role}'] = created_project['id']
                    self.log_result(f"Create project ({role})", True, f"Created project: {created_project['name']}")
                else:
                    error_msg = response.json().get('detail', 'Unknown error') if response else 'No response'
                    self.log_result(f"Create project ({role})", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")

        # Test project creation by projetista (should fail)
        if 'projetista' in self.tokens:
            test_project_data = {
                "name": "Test Project Projetista",
                "proprietario": "Test Proprietário",
                "empreiteira": "Test Empreiteira",
                "cidade": "Rio de Janeiro",
                "concessionaria": "Light",
                "tipo_projeto": "Iluminação Pública",
                "description": "This should fail",
                "responsible_id": self.users['projetista']['id'],
                "current_stage_index": 0
            }
            
            response = self.make_request('POST', 'projects', test_project_data, token=self.tokens['projetista'])
            if response and response.status_code == 403:
                self.log_result("Create project (projetista - should fail)", True, "Correctly denied access")
            else:
                self.log_result("Create project (projetista - should fail)", False, f"Expected 403, got {response.status_code if response else 'None'}")

    def test_project_details_and_operations(self):
        """Test project detail operations"""
        print(f"\n🔍 Testing Project Detail Operations")
        
        # Use admin's created project for testing
        project_id = self.test_data.get('created_project_admin')
        if not project_id:
            self.log_result("Project operations", False, "No test project available")
            return

        # Test get project details
        for role in ['admin', 'engenheiro']:
            if role in self.tokens:
                response = self.make_request('GET', f'projects/{project_id}', token=self.tokens[role])
                if response and response.status_code == 200:
                    project = response.json()
                    self.log_result(f"Get project details ({role})", True, f"Project: {project['name']}")
                else:
                    self.log_result(f"Get project details ({role})", False, f"Status: {response.status_code if response else 'None'}")

        # Test project history
        if 'admin' in self.tokens:
            response = self.make_request('GET', f'projects/{project_id}/history', token=self.tokens['admin'])
            if response and response.status_code == 200:
                history = response.json()
                self.log_result("Get project history", True, f"Found {len(history)} history entries")
            else:
                self.log_result("Get project history", False, f"Status: {response.status_code if response else 'None'}")

        # Test project documents
        if 'admin' in self.tokens:
            response = self.make_request('GET', f'projects/{project_id}/documents', token=self.tokens['admin'])
            if response and response.status_code == 200:
                documents = response.json()
                self.log_result("Get project documents", True, f"Found {len(documents)} documents")
            else:
                self.log_result("Get project documents", False, f"Status: {response.status_code if response else 'None'}")

    def test_document_upload(self):
        """Test document upload functionality"""
        print(f"\n📄 Testing Document Upload")
        
        project_id = self.test_data.get('created_project_admin')
        if not project_id or 'admin' not in self.tokens:
            self.log_result("Document upload", False, "No test project or admin token available")
            return

        # Create a test file
        test_file_content = "This is a test document for API testing"
        test_file_path = Path("/tmp/test_document.txt")
        test_file_path.write_text(test_file_content)

        try:
            with open(test_file_path, 'rb') as f:
                files = {'file': ('test_document.txt', f, 'text/plain')}
                data = {
                    'stage_index': '0',
                    'document_name': 'Test Document'
                }
                
                response = self.make_request('POST', f'projects/{project_id}/documents/upload', 
                                           data=data, files=files, token=self.tokens['admin'])
                
                if response and response.status_code == 200:
                    document = response.json()
                    self.test_data['uploaded_document_id'] = document['id']
                    self.log_result("Document upload", True, f"Uploaded: {document['document_name']}")
                else:
                    error_msg = response.json().get('detail', 'Unknown error') if response else 'No response'
                    self.log_result("Document upload", False, f"Status: {response.status_code if response else 'None'}, Error: {error_msg}")
        
        except Exception as e:
            self.log_result("Document upload", False, f"Exception: {str(e)}")
        finally:
            # Clean up test file
            if test_file_path.exists():
                test_file_path.unlink()

    def cleanup_test_data(self):
        """Clean up created test data"""
        print(f"\n🧹 Cleaning up test data")
        
        # Delete created user
        if 'created_user_id' in self.test_data and 'admin' in self.tokens:
            response = self.make_request('DELETE', f'users/{self.test_data["created_user_id"]}', 
                                       token=self.tokens['admin'])
            if response and response.status_code == 200:
                self.log_result("Delete test user", True, "User deleted")
            else:
                self.log_result("Delete test user", False, f"Status: {response.status_code if response else 'None'}")

        # Delete created stage
        if 'created_stage_id' in self.test_data and 'admin' in self.tokens:
            response = self.make_request('DELETE', f'stages/{self.test_data["created_stage_id"]}', 
                                       token=self.tokens['admin'])
            if response and response.status_code == 200:
                self.log_result("Delete test stage", True, "Stage deleted")
            else:
                self.log_result("Delete test stage", False, f"Status: {response.status_code if response else 'None'}")

        # Delete created projects
        for key in ['created_project_admin', 'created_project_engenheiro']:
            if key in self.test_data and 'admin' in self.tokens:
                response = self.make_request('DELETE', f'projects/{self.test_data[key]}', 
                                           token=self.tokens['admin'])
                if response and response.status_code == 200:
                    self.log_result(f"Delete test project ({key})", True, "Project deleted")
                else:
                    self.log_result(f"Delete test project ({key})", False, f"Status: {response.status_code if response else 'None'}")

    def run_all_tests(self):
        """Run comprehensive API tests"""
        print("🚀 Starting EletroTrack API Testing")
        print(f"Base URL: {self.base_url}")
        print("=" * 60)

        # Test credentials from the system
        test_credentials = [
            ("admin", "admin123", "admin"),
            ("carlos.silva", "eng123", "engenheiro"),
            ("joao.pereira", "proj123", "projetista")
        ]

        # Test authentication
        for username, password, role in test_credentials:
            self.test_login(username, password, role)

        # Test auth/me for all logged in users
        for role in self.tokens.keys():
            self.test_auth_me(role)

        # Test API endpoints
        self.test_users_endpoints()
        self.test_stages_endpoints()
        self.test_projects_endpoints()
        self.test_project_details_and_operations()
        self.test_document_upload()

        # Cleanup
        self.cleanup_test_data()

        # Print summary
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print(f"Total tests: {self.tests_run}")
        print(f"Passed: {self.tests_passed}")
        print(f"Failed: {len(self.failed_tests)}")
        print(f"Success rate: {(self.tests_passed/self.tests_run*100):.1f}%" if self.tests_run > 0 else "0%")

        if self.failed_tests:
            print("\n❌ FAILED TESTS:")
            for failure in self.failed_tests:
                print(f"  - {failure}")

        return len(self.failed_tests) == 0

def main():
    """Main test execution"""
    tester = EletroTrackAPITester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())