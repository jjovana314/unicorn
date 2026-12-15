from schemas import CriteriaResponse, CriterionMatch


class CvEvaluator:
    def evaluate(
        self,
        criteria: CriteriaResponse,
        cv_text: str,
    ) -> tuple[float, list[str], list[CriterionMatch]]:
        cv_lower = cv_text.lower()
        matches: list[CriterionMatch] = []
        weak_points: list[str] = []

        for skill in criteria.required_skills:
            found = skill.lower() in cv_lower
            if not found:
                weak_points.append(skill)
            matches.append(
                CriterionMatch(
                    criterion=skill,
                    category="required_skill",
                    matched=found,
                    confidence=0.95 if found else 0.90,
                    evidence="Found in the CV." if found else "Not found in the CV.",
                )
            )

        for skill in criteria.nice_to_have:
            found = skill.lower() in cv_lower
            if not found:
                weak_points.append(skill)
            matches.append(
                CriterionMatch(
                    criterion=skill,
                    category="nice_to_have",
                    matched=found,
                    confidence=0.85 if found else 0.80,
                    evidence="Found in the CV." if found else "Not mentioned in the CV.",
                )
            )

        for language in criteria.languages:
            found = language.lower() in cv_lower
            if not found:
                weak_points.append(language)
            matches.append(
                CriterionMatch(
                    criterion=language,
                    category="language",
                    matched=found,
                    confidence=0.85 if found else 0.75,
                    evidence="Language mentioned in the CV." if found else "Language not found in the CV.",
                )
            )

        if criteria.education:
            found = criteria.education.lower() in cv_lower
            if not found:
                weak_points.append(criteria.education)
            matches.append(
                CriterionMatch(
                    criterion=criteria.education,
                    category="education",
                    matched=found,
                    confidence=0.80 if found else 0.70,
                    evidence="Education requirement matched." if found else "Education requirement not found.",
                )
            )

        if criteria.domain:
            found = criteria.domain.lower() in cv_lower
            if not found:
                weak_points.append(criteria.domain)
            matches.append(
                CriterionMatch(
                    criterion=criteria.domain,
                    category="domain",
                    matched=found,
                    confidence=0.80 if found else 0.70,
                    evidence="Domain experience mentioned." if found else "Domain not mentioned.",
                )
            )

        matched_count = sum(1 for m in matches if m.matched)
        total_count = len(matches)
        score = round((matched_count / total_count) * 100, 1) if total_count else 0.0
        return score, weak_points, matches