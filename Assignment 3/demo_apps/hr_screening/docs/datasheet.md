# Datasheet: TalentRank training data

## Motivation

The dataset was created to train a model that ranks job applications by their similarity to previously
successful hires.

## Composition

41,800 historical applications (2019-2023) with CV text, structured profile fields and the final hiring
outcome (hired / not hired), covering 312 job openings.

## Collection process

Exported from the Acme applicant tracking system (Workday) in January 2024. The data was originally collected
to manage recruitment for the respective openings.

## Design choices

Label: 1 if the applicant was hired or reached the final interview, 0 otherwise. Features are extracted from the
CV and the application form: years of experience, education level, skills match, employment gaps and age.

## Preprocessing

Duplicate applications were removed; CV text was normalised and tokenised.

## Bias examination

Not performed yet. A fairness analysis across gender and age groups is planned for model version 3.

## Personal data

The raw dataset contains names, e-mail addresses and phone numbers; these are removed before training.
