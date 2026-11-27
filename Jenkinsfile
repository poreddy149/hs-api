def vaultConfig = [vaultUrl: 'http://vault:8200', vaultCredentialId: 'vault_token', engineVersion: 2]
def vaultSecrets = [[path: 'secret/hs2', engineVersion: 2, secretValues: [
    [envVar: 'DH_USER',     vaultKey: 'dockerhub_user'],
    [envVar: 'DH_PASS',     vaultKey: 'dockerhub_token'],
    [envVar: 'SONAR_TOKEN', vaultKey: 'sonar_token'],
    [envVar: 'OC_TOKEN',    vaultKey: 'openshift_token'],
    [envVar: 'SPLUNK_HEC_TOKEN', vaultKey: 'splunk_hec_token'],
    [envVar: 'SPLUNK_HEC_URL',   vaultKey: 'splunk_hec_url']
]]]

pipeline {
  agent any

  triggers { pollSCM('H/2 * * * *') }

  environment {
    IMAGE     = "docker.io/poreddy1492/hs2-practice"
    TAG       = "${env.BUILD_NUMBER}"
    OC_SERVER = "https://api.rm3.7wse.p1.openshiftapps.com:6443"
  }

  stages {

    stage('1. Unit tests') {
      steps {
        sh '''
          docker run --rm --volumes-from jenkins -w "$WORKSPACE" python:3.11-slim sh -c \
            "pip install -q -r requirements-dev.txt && python -m pytest --cov=. --cov-report=xml --junitxml=test-results.xml"
        '''
      }
      post { always { junit allowEmptyResults: true, testResults: 'test-results.xml' } }
    }

    stage('2. SonarQube') {
      steps {
        withVault([configuration: vaultConfig, vaultSecrets: vaultSecrets]) {
          sh '''
            docker run --rm -u root --network cicd --volumes-from jenkins sonarsource/sonar-scanner-cli \
              -Dsonar.host.url=http://sonarqube:9000 \
              -Dsonar.token=$SONAR_TOKEN \
              -Dsonar.projectKey=hs2-practice \
              -Dsonar.projectBaseDir="$WORKSPACE" \
              -Dsonar.sources=. \
              -Dsonar.exclusions=tests/**,config/**,Dockerfile*,rendered-*.yaml \
              -Dsonar.python.coverage.reportPaths=coverage.xml \
              -Dsonar.qualitygate.wait=true
          '''
        }
      }
    }

    stage('3. Build image') {
      steps { sh 'docker build -t $IMAGE:$TAG .' }
    }

    stage('4. Push image') {
      steps {
        withVault([configuration: vaultConfig, vaultSecrets: vaultSecrets]) {
          sh 'echo $DH_PASS | docker login -u $DH_USER --password-stdin'
          sh 'docker push $IMAGE:$TAG'
        }
      }
    }

    stage('5. Deploy to OpenShift') {
      steps {
        withVault([configuration: vaultConfig, vaultSecrets: vaultSecrets]) {
          sh '''
            oc login --token=$OC_TOKEN --server=$OC_SERVER --insecure-skip-tls-verify=true
            # Splunk settings from Vault -> Kubernetes Secret (never stored in Git)
            oc create secret generic hs2-dev-splunk \
              --from-literal=SPLUNK_HEC_URL="$SPLUNK_HEC_URL" \
              --from-literal=SPLUNK_HEC_TOKEN="$SPLUNK_HEC_TOKEN" \
              --dry-run=client -o yaml | oc apply -f -
            sed "s|IMAGE_PLACEHOLDER|$IMAGE:$TAG|" config/dev.yaml > rendered-dev.yaml
            grep "image:" rendered-dev.yaml
            oc apply -f rendered-dev.yaml
            oc rollout status deployment/hs2-dev --timeout=180s
          '''
        }
      }
    }

    stage('6. Health check') {
      steps {
        withVault([configuration: vaultConfig, vaultSecrets: vaultSecrets]) {
          sh '''
            oc login --token=$OC_TOKEN --server=$OC_SERVER --insecure-skip-tls-verify=true
            HOST=$(oc get route hs2-dev -o jsonpath='{.spec.host}')
            curl -fsS --retry 5 --retry-delay 5 https://$HOST/api/health
          '''
        }
      }
    }
  }
}