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
                dir('test-results') { deleteDir() }
                dir('allure-results') { deleteDir() }
            }
        }
        stage('Collect cases') {
            steps {
                sh 'python run_test.py --collect-only'
            }
        }
        stage('Sync cases') {
            steps {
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
                    stage('Upload results') {
                        catchError(buildResult: 'UNSTABLE', stageResult: 'FAILURE') {
                            withEnv(["TDF_RUN_NAME=${env.JOB_NAME}"]) {
                                withCredentials([string(credentialsId: 'testdataflow-api-key', variable: 'TDF_TOKEN')]) {
                                    sh 'python -m src.tdf_sync upload-results'
                                }
                            }
                        }
                    }
                    stage('Publish reports') {
                        try {
                            junit testResults: 'test-results/junit.xml', allowEmptyResults: false
                        } finally {
                            try {
                                catchError(buildResult: 'UNSTABLE', stageResult: 'FAILURE') {
                                    allure allureVersion: '2', commandline: 'Allure 2.43.0',
                                        includeProperties: false, jdk: '', reportBuildPolicy: 'ALWAYS',
                                        resultPolicy: 'LEAVE_AS_IS', results: [[path: 'allure-results']]
                                }
                            } finally {
                                archiveArtifacts artifacts: 'test-results/*.xml,test-results/*.json,allure-results/**', allowEmptyArchive: true
                            }
                        }
                    }
                } else {
                    echo 'No JUnit report was generated. Check collection/setup errors; no execution results were fabricated.'
                    archiveArtifacts artifacts: 'test-results/*.json,allure-results/**', allowEmptyArchive: true
                }
            }
        }
    }
}
