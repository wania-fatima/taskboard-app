// TaskBoard CI/CD pipeline - CSC418 Assignment 3
// Triggered by a GitHub push (webhook). Deploys the app with Docker Compose,
// runs the Selenium test suite in a Docker container (headless Chrome),
// then emails the results to the person who made the push (read from the commit).

pipeline {
    agent any

    triggers {
        githubPush()
    }

    environment {
        // Repository holding the Selenium test code (change wania-fatima)
        TEST_REPO_URL   = 'https://github.com/wania-fatima/taskboard-tests.git'
        TEST_REPO_BRANCH = 'main'
        COMPOSE_PROJECT  = 'todoapp'          // must match "name:" in docker-compose.yml
        APP_NETWORK      = 'todoapp_default'  // network created by Docker Compose
        TEST_IMAGE       = 'taskboard-selenium-tests'
        APP_PUBLIC_HOST  = '16.176.195.164'      // used for the link in the email
    }

    options {
        buildDiscarder(logRotator(numToKeepStr: '15'))
        disableConcurrentBuilds()
    }

    stages {
        stage('Checkout Application') {
            steps {
                checkout scm
                script {
                    // Email of whoever authored the pushed commit - never hard-coded
                    env.COMMITTER_EMAIL = sh(script: "git log -1 --pretty=format:'%ae'", returnStdout: true).trim()
                    env.COMMITTER_NAME  = sh(script: "git log -1 --pretty=format:'%an'", returnStdout: true).trim()
                    env.COMMIT_MESSAGE  = sh(script: "git log -1 --pretty=format:'%s'",  returnStdout: true).trim()
                    env.COMMIT_SHA      = sh(script: "git rev-parse --short HEAD",       returnStdout: true).trim()
                    echo "Commit ${env.COMMIT_SHA} by ${env.COMMITTER_NAME} <${env.COMMITTER_EMAIL}>"
                }
            }
        }

        stage('Build & Deploy Application') {
            steps {
                sh 'docker compose -p $COMPOSE_PROJECT up -d --build'
                // Wait until the app answers its health check (it waits for MySQL)
                sh '''
                    for i in $(seq 1 60); do
                        if curl -fs http://localhost/health; then
                            echo ""; echo "Application is up"; exit 0
                        fi
                        sleep 3
                    done
                    echo "Application did not become healthy"
                    docker compose -p $COMPOSE_PROJECT logs --tail=50
                    exit 1
                '''
            }
        }

        stage('Checkout Tests') {
            steps {
                dir('selenium-tests') {
                    git branch: "${TEST_REPO_BRANCH}", url: "${TEST_REPO_URL}"
                }
            }
        }

        stage('Test (Selenium in Docker)') {
            steps {
                dir('selenium-tests') {
                    sh 'docker build -t $TEST_IMAGE .'
                }
                sh 'rm -rf test-results && mkdir -p test-results'
                // Run the tests inside a container on the app's Docker network.
                // "|| true" lets the pipeline continue to reporting; the junit step
                // marks the build UNSTABLE if any test fails.
                sh '''
                    docker run --rm \
                        --shm-size=1g \
                        --user $(id -u):$(id -g) \
                        --network $APP_NETWORK \
                        -e BASE_URL=http://web:5000 \
                        -v "$WORKSPACE/test-results:/results" \
                        $TEST_IMAGE | tee test-results/console.txt || true
                '''
            }
        }
    }

    post {
        always {
            script {
                def summary = junit(testResults: 'test-results/results.xml', allowEmptyResults: true)
                def status = currentBuild.currentResult

                emailext(
                    to: env.COMMITTER_EMAIL,
                    subject: "[TaskBoard] Build #${env.BUILD_NUMBER} ${status}: ${summary.passCount}/${summary.totalCount} tests passed",
                    mimeType: 'text/html',
                    attachmentsPattern: 'test-results/results.xml, test-results/console.txt',
                    body: """
                        <h2>TaskBoard Selenium Test Results</h2>
                        <p>Hi ${env.COMMITTER_NAME}, your push triggered build
                           <b>#${env.BUILD_NUMBER}</b> of <b>${env.JOB_NAME}</b>.</p>
                        <table border="1" cellpadding="6" cellspacing="0">
                          <tr><td>Commit</td><td>${env.COMMIT_SHA} - ${env.COMMIT_MESSAGE}</td></tr>
                          <tr><td>Build status</td><td><b>${status}</b></td></tr>
                          <tr><td>Total tests</td><td>${summary.totalCount}</td></tr>
                          <tr><td>Passed</td><td style="color:green">${summary.passCount}</td></tr>
                          <tr><td>Failed</td><td style="color:red">${summary.failCount}</td></tr>
                          <tr><td>Skipped</td><td>${summary.skipCount}</td></tr>
                        </table>
                        <p>Application: <a href="http://${env.APP_PUBLIC_HOST}/">deployment</a><br>
                           Build details: <a href="${env.BUILD_URL}">${env.BUILD_URL}</a><br>
                           Test report: <a href="${env.BUILD_URL}testReport/">${env.BUILD_URL}testReport/</a></p>
                        <p>The JUnit XML report and the full test log are attached.</p>
                    """
                )
            }
        }
    }
}
