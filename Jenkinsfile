pipeline {
    agent any

    options {
        timestamps()
        timeout(time: 30, unit: 'MINUTES')
    }

    triggers {
        cron('H 2 * * *')  // nightly run against the real model
    }

    parameters {
        choice(name: 'BOT_MODE', choices: ['real', 'fake'],
               description: 'real calls Claude (needs the anthropic-api-key credential), fake is free')
    }

    environment {
        COMPOSE_PROJECT_NAME = "aibot-${BUILD_NUMBER}"  // parallel builds don't clash
        BOT_MODE = "${params.BOT_MODE}"
        ANTHROPIC_API_KEY = credentials('anthropic-api-key')
    }

    stages {
        stage('Build images') {
            steps {
                sh 'docker compose build --quiet'
            }
        }
        stage('Run tests') {
            steps {
                script {
                    // Failed tests mark the build UNSTABLE (yellow), not FAILED: the pipeline itself worked
                    int status = sh(script: 'docker compose up --exit-code-from tests', returnStatus: true)
                    if (status != 0) {
                        unstable('Some tests failed')
                    }
                }
            }
        }
    }

    post {
        always {
            sh 'rm -rf allure-results && docker compose cp tests:/suite/allure-results . || true'
            allure results: [[path: 'allure-results']]
            sh 'docker compose down -v || true'
        }
    }
}
