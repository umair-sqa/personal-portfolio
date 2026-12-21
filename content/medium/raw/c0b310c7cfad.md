# Content from https://umairqa.medium.com/tackling-jest-import-errors-how-to-fix-the-defaults-headache-c0b310c7cfad

Page image: https://miro.medium.com/v2/da:true/resize:fit:1200/0*_woEGLVLVAW19REE

Medium

# Tackling Jest Import Errors: How to Fix the ‘Defaults’ Headache

UmairQA

Sep 5, 2024

Press enter or click to view image in full size

Photo by Markus Spiske on Unsplash

If you’re deep into writing tests with Jest and hit a roadblock with an import error like this:

```
import { defaults } from 'jest-config';                          ~~~~~~~~~~~~~
```

Welcome to the club! This common issue has stumped many developers, especially when dealing with different Jest versions and configuration setups. But fear not — we’ve got the fix to get you back to green tests in no time.

## The Mystery Behind the Error

This error is likely related to how Jest handles imports from `jest-config`. Whether it's version mismatches, missing dependencies, or outdated documentation, there are a few likely suspects. The good news? Each one has a pretty simple solution.

## Step 1: Check Your Jest Version

First things first, let’s make sure your Jest version is compatible with the way you’re trying to import `defaults`. Sometimes, Jest's API changes and methods or exports can move or disappear between updates.

Run this command to check your version:

```
npm list jest
```

Compare your version with the official Jest docs to ensure that you’re using an import method that aligns with your version.

## Written by UmairQA

Experienced SDET skilled in JavaScript, Python, Cypress, Playwright, CI/CD, Jenkins, Git, Selenium, API testing, Postgres, and MySQL, for robust QA automation.
