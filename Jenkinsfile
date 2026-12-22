pipeline {
    agent { label 'autotest-testdataflow-agent' }
    options {
        disableConcurrentBuilds()
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20', artifactNumToKeepStr: '10'))
        skipDefaultCheckout()
        timestamps()
    }
    triggers { cron('TZ=Asia/Shanghai\nH 2 * * *') }
    environment {
        TDF_URL = "${params.target_url}"
        TDF_TEST_URL = "${params.target_url}"
        TDF_PROJECT_KEY = 'TDF'
        TDF_HEADLESS = 'true'
        PYTHONUTF8 = '1'
    }
    stages {
        stage('Checkout') {
            steps {
                script {
                    def revision = checkout scm
                    env.GIT_COMMIT = revision.GIT_COMMIT
                    env.GIT_BRANCH = revision.GIT_BRANCH
                }
            }
        }
        stage('Collect and sync cases') {
            steps {
                sh 'python run_test.py --collect-only'
                catchError(buildResult: 'UNSTABLE', stageResult: 'FAILURE') {
                    withCredentials([string(credentialsId: 'testdataflow-api-key', variable: 'TDF_TOKEN')]) {
                        sh 'python -m src.tdf_sync sync-cases'
                    }
                }
            }
        }
        stage('Run selected tests') {
            steps {
                script {
                    def selected = params.smoke_case ?: ''
                    withEnv(["SELECTED_CASES=${selected}"]) {
                        withCredentials([usernamePassword(credentialsId: 'testdataflow-ui-user', usernameVariable: 'TDF_TEST_USERNAME', passwordVariable: 'TDF_TEST_PASSWORD')]) {
                            int code = sh(script: 'python run_test.py "$SELECTED_CASES"', returnStatus: true)
                            if (code == 1) {
                                unstable('Some tests failed; results will still be uploaded')
                            } else if (code != 0) {
                                error("pytest execution error: ${code}")
                            }
                        }
                    }
                }
            }
        }
    }
    post {
        always {
            script {
                if (fileExists('test-results/junit.xml')) {
                    try {
                        withEnv(["TDF_RUN_NAME=${env.JOB_NAME}-${env.BUILD_NUMBER}"]) {
                            withCredentials([string(credentialsId: 'testdataflow-api-key', variable: 'TDF_TOKEN')]) {
                                sh 'python -m src.tdf_sync upload-results'
                            }
                        }
                    } finally {
                        junit testResults: 'test-results/junit.xml', allowEmptyResults: false
                        archiveArtifacts artifacts: 'test-results/*.xml,test-results/*.json,allure-results/**', allowEmptyArchive: true
                    }
                } else {
                    echo 'No JUnit report was generated. Check collection/setup errors; no execution results were fabricated.'
                    archiveArtifacts artifacts: 'test-results/*.json,allure-results/**', allowEmptyArchive: true
                }
            }
        }
    }
}
