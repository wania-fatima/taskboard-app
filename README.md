# TaskBoard – Flask + MySQL To-Do App

A simple to-do web application (CSC418 DevOps, Assignment 3).

- **Stack:** Python Flask, MySQL 8, Docker Compose
- **CI/CD:** Jenkins on AWS EC2 (`Jenkinsfile`), triggered by a GitHub webhook on every push
- **Tests:** 24 Selenium tests (headless Chrome) in [taskboard-tests](https://github.com/wania-fatima/taskboard-tests), run in a Docker container
- **Results:** emailed to the author of the pushed commit

Run locally: `docker compose up -d --build`, then open http://localhost

## Pipeline

Every push to `main` triggers the Jenkins pipeline through a GitHub webhook.
