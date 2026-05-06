# AWS IAM Expert Q&A (100 Questions)

## IAM Fundamentals

### 1. What is AWS IAM?
**Answer:** Identity and Access Management — global service for controlling access to AWS resources. Manages authentication (who) and authorization (what). Free service. Components: users, groups, roles, policies. Root account should be secured and rarely used.

### 2. What is the root account?
**Answer:** Account created with AWS signup. Has unrestricted access. Best practices: enable MFA, create admin IAM user, don't use for daily tasks. Only root can: change account settings, close account, restore permissions, change support plan, create CloudFront key pairs.

### 3. What is an IAM user?
**Answer:** Identity representing person or application. Has permanent credentials (password, access keys). Belongs to account. Max 5,000 users per account. Can belong to groups. Can assume roles. Best practice: one user per person, no shared credentials.

### 4. What is an IAM group?
**Answer:** Collection of IAM users. Simplifies permission management — attach policies to group, not individual users. Users inherit group policies. No nesting (groups can't contain groups). User can belong to multiple groups (max 10). Not a true identity — can't be used in resource policies.

### 5. What is an IAM role?
**Answer:** Identity with permissions but no permanent credentials. Assumed by trusted entities (users, services, accounts). Temporary security credentials via STS. Use cases: EC2 instance access, cross-account, federation, Lambda execution. Preferred over access keys.

### 6. What is an IAM policy?
**Answer:** JSON document defining permissions. Evaluated when principal makes request. Types: identity-based (attached to user/group/role), resource-based (attached to resource), permission boundary, SCP, session policy. Default deny — explicit allow needed.

### 7. What is the policy evaluation logic?
**Answer:** Order: explicit DENY wins → SCPs evaluated → resource-based policies → permission boundaries → session policies → identity-based policies. Default is DENY. Explicit DENY always overrides any ALLOW. Cross-account: both sides must allow.

### 8. What is an ARN?
**Answer:** Amazon Resource Name — unique identifier for AWS resources. Format: arn:partition:service:region:account-id:resource. Examples: arn:aws:s3:::my-bucket, arn:aws:iam::123456789012:user/admin. Used in policies for resource specification.

### 9. What is the principal element?
**Answer:** Entity allowed/denied access in resource-based policies. Types: AWS account (arn:aws:iam::123456789012:root), IAM user, IAM role, federated user, AWS service. "*" for anonymous access. Not used in identity-based policies (implicit from attachment).

### 10. What is the difference between authentication and authorization in IAM?
**Answer:** Authentication: proving identity (username/password, access keys, MFA, session token). Authorization: determining allowed actions (policy evaluation). IAM handles both. Authentication happens first, then authorization evaluated per request.

## Policies Deep Dive

### 11. What is an identity-based policy?
**Answer:** Attached to IAM user, group, or role. Types: AWS managed (created by AWS), customer managed (created by you), inline (embedded in single entity). Defines what the identity CAN do. JSON format with Effect, Action, Resource, Condition.

### 12. What is a resource-based policy?
**Answer:** Attached to resource (S3 bucket, SQS queue, KMS key, Lambda). Specifies who (Principal) can access the resource. Inline only (no managed). Enables cross-account access without role assumption. Both identity AND resource policy must allow (same account).

### 13. What is a permission boundary?
**Answer:** Advanced IAM feature. Sets maximum permissions an identity-based policy can grant. Doesn't grant permissions itself — intersects with identity policies. Use case: delegate user creation while limiting their permissions. Prevents privilege escalation.

### 14. What is an SCP (Service Control Policy)?
**Answer:** AWS Organizations policy setting maximum permissions for member accounts. Doesn't grant permissions. Restricts what identity-based policies can allow. Applied to OUs or accounts. Root account affected. Doesn't affect service-linked roles.

### 15. What is a session policy?
**Answer:** Passed when assuming role or federating. Limits session permissions (intersection with role policy). AssumeRole, GetFederationToken APIs. Use for temporary permission scoping. Optional — default is role's full permissions.

### 16. What is policy versioning?
**Answer:** Customer managed policies support up to 5 versions. One default version (active). Create new version, set as default. Rollback by changing default version. Managed policies only — inline policies don't version.

### 17. What is the Effect element?
**Answer:** Allow or Deny. Required in every policy statement. Explicit Deny always wins. If no explicit Allow, default is Deny. Never use "Effect": "Allow" with "Action": "*" and "Resource": "*" (admin access).

### 18. What is the Action element?
**Answer:** AWS service actions to allow/deny. Format: service:action (s3:GetObject, ec2:RunInstances). Wildcards: s3:Get*, s3:* (all S3), * (all actions). NotAction: everything except specified (careful — very broad).

### 19. What is the Resource element?
**Answer:** ARN(s) the action applies to. Specific: arn:aws:s3:::my-bucket/prefix/*. Wildcard: * (all resources). NotResource: everything except specified. Some actions don't support resource-level (use *). Always be as specific as possible.

### 20. What is the Condition element?
**Answer:** Optional conditions for policy evaluation. Operators: StringEquals, StringLike, IpAddress, DateGreaterThan, Bool, ArnLike. Keys: aws:SourceIp, aws:RequestedRegion, aws:PrincipalTag, s3:prefix. Multiple conditions ANDed, multiple values ORed.

## Roles & Trust

### 21. What is a trust policy?
**Answer:** Resource-based policy on IAM role defining who can assume it. Principal element specifies trusted entities. Action: sts:AssumeRole, sts:AssumeRoleWithSAML, sts:AssumeRoleWithWebIdentity. Conditions for additional restrictions.

### 22. What is AssumeRole?
**Answer:** STS API to get temporary credentials for a role. Returns: AccessKeyId, SecretAccessKey, SessionToken, Expiration. Caller must be allowed in trust policy AND have iam:AssumeRole permission (for IAM users). Duration: 1-12 hours.

### 23. What is cross-account access?
**Answer:** Account A role trusts Account B. Account B user/role assumes Account A role. Requires: trust policy in A allows B, identity policy in B allows sts:AssumeRole. Alternative: resource-based policies (S3, KMS, SNS). External ID for third-party access.

### 24. What is an external ID?
**Answer:** Condition in trust policy for third-party cross-account access. Prevents confused deputy problem. Third party provides unique external ID. Trust policy: Condition: StringEquals: sts:ExternalId: "uniqueID". Not a secret — a unique identifier.

### 25. What is the confused deputy problem?
**Answer:** Third-party service (deputy) tricked into acting on wrong customer's resources. Example: Service A assumes role in your account but is manipulated by another customer. External ID prevents this by binding trust to specific relationship.

### 26. What is a service-linked role?
**Answer:** IAM role predefined by AWS service. Permissions for service to act on your behalf. Can't modify permissions (read-only). Auto-created by some services. Trust policy allows only that service. Example: AWSServiceRoleForElasticLoadBalancing.

### 27. What is an instance profile?
**Answer:** Container for IAM role attached to EC2 instance. EC2 instances assume the role for AWS API access. No access keys on instance. Credentials auto-rotated. Instance metadata service provides credentials. One role per instance profile.

### 28. What is a service role?
**Answer:** Role assumed by AWS service (EC2, Lambda, ECS). Trust policy: "Service": "lambda.amazonaws.com". Permissions for service operations. Different from service-linked role (customizable). Execution role in Lambda context.

### 29. What is role chaining?
**Answer:** Assuming a role from another assumed role. Role A assumes Role B, which assumes Role C. Each role has trust policy. Max session duration: 1 hour for chained roles (limitation). Useful for multi-account workflows.

### 30. What are session tags?
**Answer:** Key-value pairs passed during AssumeRole. Available as condition keys (aws:PrincipalTag). Transitive: pass to subsequent role assumptions. Use for ABAC (Attribute-Based Access Control). Max 50 tags per session.

## Access Keys & Credentials

### 31. What are access keys?
**Answer:** Long-term credentials for AWS CLI/API access. Access Key ID + Secret Access Key. Max 2 per user. Best practice: rotate regularly, use roles instead. Never embed in code. Never share. Delete unused keys.

### 32. How to rotate access keys?
**Answer:** Create second access key → update applications → test → deactivate old key → verify no issues → delete old key. Automate with AWS Config rule (access-keys-rotated). Rotation period: 90 days recommended.

### 33. What is MFA (Multi-Factor Authentication)?
**Answer:** Second authentication factor. Types: virtual MFA (authenticator app), hardware TOTP token, FIDO2 security key, hardware key fob. Enable on root account and IAM users. Condition key: aws:MultiFactorAuthPresent for MFA-protected API access.

### 34. What is MFA-protected API access?
**Answer:** Require MFA for sensitive operations. Condition: "Bool": {"aws:MultiFactorAuthPresent": "true"}. Or "NumericLessThan": {"aws:MultiFactorAuthAge": "3600"} for freshness. Use for: S3 delete, IAM changes, billing access.

### 35. What is credential report?
**Answer:** CSV report of all IAM users and credential status. Shows: password/access key last used, MFA enabled, last rotation. Generate via console or API (iam:GenerateCredentialReport). Audit tool for compliance. One report per account.

### 36. What is IAM access analyzer?
**Answer:** Identifies resources shared externally. Analyzes: S3 buckets, IAM roles, KMS keys, Lambda, SQS, Secrets Manager. Zone of trust (account or organization). Findings: public or cross-account access. Validates policies before deployment.

### 37. What is IAM Access Advisor?
**Answer:** Shows service permissions granted and when last accessed. Per-user, role, or group. Data retention: 400 days. Use to identify unused permissions and implement least privilege. Accessible via console or API.

### 38. What is last accessed information?
**Answer:** Tracks when each service was last used by identity. Action-level last accessed (some services). Use for permission rightsizing. Remove unused permissions. Available via console, CLI (generate-service-last-accessed-details).

### 39. What is AWS STS?
**Answer:** Security Token Service — provides temporary credentials. APIs: AssumeRole, AssumeRoleWithSAML, AssumeRoleWithWebIdentity, GetSessionToken, GetFederationToken, GetCallerIdentity. Credentials: access key + secret key + session token. Global service with regional endpoints.

### 40. What is GetSessionToken?
**Answer:** STS API for temporary credentials using IAM user credentials. Used for MFA-protected API access. Returns temporary credentials with MFA context. Duration: 15 min to 36 hours. Not for cross-account — use AssumeRole instead.

## Federation & Identity

### 41. What is identity federation?
**Answer:** External identities access AWS without IAM users. Types: SAML 2.0 (enterprise SSO), Web Identity (social login), Custom (broker-based), IAM Identity Center (recommended). Reduces IAM user management. Centralizes identity.

### 42. What is SAML 2.0 federation?
**Answer:** Enterprise SSO via SAML identity provider (ADFS, Okta, Ping). User authenticates with IdP → SAML assertion → AssumeRoleWithSAML → temporary credentials. Federation requires: SAML provider in IAM, role trust policy.

### 43. What is web identity federation?
**Answer:** Users authenticate with web IdP (Amazon, Facebook, Google). AssumeRoleWithWebIdentity. Better approach: use Cognito Identity Pools (handles token exchange). Useful for mobile/web apps accessing AWS directly.

### 44. What is IAM Identity Center (SSO)?
**Answer:** Centralized access management for AWS accounts and applications. Successor to AWS SSO. Identity sources: built-in, Active Directory, external IdP (SAML). Permission sets define access. Recommended for multi-account access management.

### 45. What is a permission set?
**Answer:** IAM Identity Center template defining permissions. Assigned to users/groups for specific accounts. Creates IAM roles in target accounts. AWS managed or custom policies. Max session duration configurable. Simplifies multi-account permissions.

### 46. What is ABAC?
**Answer:** Attribute-Based Access Control using tags. Policy conditions match principal tags with resource tags. Example: "StringEquals": {"aws:ResourceTag/Project": "${aws:PrincipalTag/Project}"}. Scales without policy per-resource. Dynamic, flexible authorization.

### 47. What is Cognito User Pools?
**Answer:** Managed user directory for application auth. Sign-up, sign-in, MFA, password policies. JWT tokens for API authorization. Integration with ALB. Customizable UI. Not IAM — separate identity service for application users.

### 48. What is Cognito Identity Pools?
**Answer:** Temporary AWS credentials for authenticated/unauthenticated users. Maps identities to IAM roles. Identity providers: Cognito User Pools, social, SAML, OpenID Connect. STS credentials returned. Mobile/web app AWS access.

### 49. What is AWS Directory Service?
**Answer:** Managed Microsoft Active Directory. Types: AWS Managed Microsoft AD (full AD), AD Connector (proxy to on-premises), Simple AD (Samba). Integrates with IAM for AD-based AWS access. Windows workloads, SSO.

### 50. What is custom identity broker?
**Answer:** Application mediating between corporate identity store and AWS. Authenticates user → calls STS AssumeRole/GetFederationToken → returns temporary credentials. Custom logic for identity mapping. Legacy approach — prefer IAM Identity Center.

## Best Practices & Security

### 51. What is least privilege principle?
**Answer:** Grant only permissions needed for the task. Start with minimum, add as needed. Use Access Advisor to identify unused permissions. Avoid wildcard (*) actions and resources. Regular permission audits. Most important IAM security principle.

### 52. What is IAM policy simulator?
**Answer:** Test IAM policies without deploying. Simulates API calls against policies. Evaluate: identity-based, resource-based, SCPs, permission boundaries. Debug access denied issues. Available in console and API. Test before applying.

### 53. What is policy validation?
**Answer:** IAM Access Analyzer policy validation. Checks policy grammar, best practices, security warnings. Categories: errors, warnings, suggestions, security. Catches: overly permissive, unused conditions, wildcard risks. Integrate in CI/CD.

### 54. What is AWS Organizations?
**Answer:** Centrally manage multiple AWS accounts. Organizational Units (OUs) for grouping. SCPs for permission guardrails. Consolidated billing. Account factory. Service control at organizational level. Foundation for multi-account strategy.

### 55. What is an OU (Organizational Unit)?
**Answer:** Container for accounts in AWS Organizations. Hierarchical structure (nested OUs). SCPs applied to OUs affect all member accounts. Examples: Production OU, Development OU, Security OU, Sandbox OU. Organize by environment, team, or function.

### 56. What is tag-based access control?
**Answer:** Use resource tags in IAM policy conditions. Condition: aws:ResourceTag/key. Control access based on resource classification. Example: allow EC2 actions only on instances tagged Environment=dev. Requires consistent tagging strategy.

### 57. What is IAM password policy?
**Answer:** Rules for IAM user passwords. Configure: minimum length, character requirements (uppercase, lowercase, numbers, symbols), expiration, prevent reuse, allow self-change. Applies account-wide. Enforce strong passwords.

### 58. What is account-level settings?
**Answer:** IAM account alias (friendly name for login URL). Password policy. STS endpoint activation per region. Security token service enabled regions. Account signing certificates. Configured in IAM console settings.

### 59. What is the IAM quotas/limits?
**Answer:** Users: 5,000. Groups: 300. Roles: 1,000. Managed policies per account: 1,500. Inline policy size: 2,048 chars. Managed policy size: 6,144 chars. Groups per user: 10. Most are adjustable via service quotas.

### 60. How to audit IAM?
**Answer:** Credential report (user overview), Access Advisor (service usage), IAM Access Analyzer (external access), CloudTrail (API logging), AWS Config rules (compliance). Regular reviews. Automate with Lambda. Alert on violations.

## Advanced IAM Patterns

### 61. What is policy variable?
**Answer:** Dynamic values in policies. ${aws:username}: requesting user. ${aws:PrincipalTag/key}: tag value. ${aws:CurrentTime}: request time. Example: allow S3 access only to user's folder: Resource: "arn:aws:s3:::bucket/${aws:username}/*". Context-based permissions.

### 62. What is NotAction?
**Answer:** Matches everything EXCEPT specified actions. NOT a deny — it's an inverted allow/deny match. Example: Allow all actions NotAction: [iam:*, organizations:*] — grants all except IAM and Organizations. Use carefully to avoid unintended access.

### 63. What is NotResource?
**Answer:** Matches everything EXCEPT specified resources. Use with caution. Example: Deny all S3 actions NotResource: arn:aws:s3:::approved-bucket/* — denies access to all buckets except approved. Can be overly broad if misused.

### 64. What is NotPrincipal?
**Answer:** Matches everyone EXCEPT specified principals. Used in deny statements for "deny all except these principals." Very careful usage required. Doesn't work well with assumed roles. Prefer Condition with aws:PrincipalArn instead.

### 65. What is a wildcard in policies?
**Answer:** * matches any combination of characters. ? matches single character. In Actions: s3:Get* (all Get actions). In Resources: arn:aws:s3:::my-bucket/* (all objects). In Conditions: StringLike with wildcards. Avoid overly broad wildcards.

### 66. What is IP-based access restriction?
**Answer:** Condition: aws:SourceIp or aws:VpcSourceIp. Restrict API access to specific IPs/CIDRs. IpAddress operator for allow, NotIpAddress for deny. Note: doesn't work for calls via AWS services (use VPC endpoint conditions instead).

### 67. What is VPC-based access restriction?
**Answer:** Condition: aws:SourceVpc (specific VPC) or aws:SourceVpce (specific endpoint). More reliable than IP-based for VPC resources. Use with S3 bucket policies. Restricts access to specific VPCs/endpoints.

### 68. What is time-based access restriction?
**Answer:** Condition: aws:CurrentTime, aws:EpochTime. DateGreaterThan/DateLessThan operators. Example: allow access only during business hours. aws:TokenIssueTime for session age. Temporary access windows.

### 69. What is tag-based authorization?
**Answer:** Condition keys: aws:RequestTag (tag on request), aws:ResourceTag (existing resource tag), aws:TagKeys (enforce required/forbidden tags). Example: only allow ec2:RunInstances if tag "CostCenter" is set. Enforce tagging compliance.

### 70. What is region restriction?
**Answer:** Condition: aws:RequestedRegion. Restrict operations to specific regions. SCP: Deny all actions in non-approved regions. Exception: global services (IAM, Route 53, CloudFront). Compliance/data sovereignty enforcement.

## Service-Specific IAM

### 71. What is S3 bucket policy?
**Answer:** Resource-based policy on S3 bucket. Controls access at bucket/object level. Cross-account access without role. Public access blocking. VPC endpoint restrictions. Combines with IAM policies (both must allow in same account, either in cross-account).

### 72. What is S3 ACL vs bucket policy?
**Answer:** ACL: legacy, limited, per-object/bucket. Bucket policy: powerful, JSON, flexible conditions. Best practice: disable ACLs (S3 Object Ownership = Bucket owner enforced). Use bucket policies and IAM policies instead.

### 73. What is KMS key policy?
**Answer:** Resource-based policy on KMS key. REQUIRED for access (unlike most services). Default key policy: root account full access. Must explicitly grant permissions. Cross-account: key policy + IAM policy. Grants for fine-grained key access.

### 74. What is Lambda execution role?
**Answer:** IAM role assumed by Lambda function. Defines what AWS services/resources Lambda can access. Trust: lambda.amazonaws.com. AWSLambdaBasicExecutionRole for CloudWatch Logs. Add permissions for S3, DynamoDB, etc. One role per function (best practice).

### 75. What is Lambda resource policy?
**Answer:** Resource-based policy on Lambda function. Controls who can invoke the function. Grant: API Gateway, S3, SNS, other accounts. Doesn't control what Lambda can access (that's execution role). Both needed for event sources.

### 76. What is EC2 instance role?
**Answer:** IAM role attached via instance profile. Provides temporary credentials via instance metadata (http://169.254.169.254). Auto-rotated by EC2. Application uses SDK (auto-discovers credentials). No access keys on instance. Essential security practice.

### 77. What is ECS task role?
**Answer:** IAM role for ECS task (container). Defines permissions for application in container. Separate from EC2 instance role (task-level isolation). Task execution role: pull images, send logs. Different from task role.

### 78. What is RDS IAM authentication?
**Answer:** Database authentication using IAM instead of passwords. Generate auth token via STS. Short-lived (15 min). Supports MySQL, PostgreSQL. Managed credential rotation. Enable on DB instance + IAM policy + DB user mapping.

### 79. What is API Gateway authorization?
**Answer:** Methods: IAM (signed requests), Cognito User Pools (JWT), Lambda Authorizer (custom logic). IAM: uses SigV4 signing. Resource policy for cross-account/VPC access. Fine-grained: per-method IAM permissions.

### 80. What is Secrets Manager IAM integration?
**Answer:** IAM policy: secretsmanager:GetSecretValue. Resource policy on secret for cross-account. KMS permissions needed for encrypted secrets. Automatic rotation with Lambda. VPC endpoint for private access. No hardcoded credentials.

## Compliance & Governance

### 81. What is AWS Config for IAM?
**Answer:** Managed rules: iam-password-policy, root-account-mfa-enabled, iam-user-no-policies-check, access-keys-rotated, iam-root-access-key-check. Custom rules possible. Remediation via SSM. Continuous compliance monitoring.

### 82. What is CloudTrail for IAM?
**Answer:** Logs all IAM API calls. Events: CreateUser, AttachPolicy, AssumeRole, ConsoleLogin. Management events logged by default. Data events optional. Who did what, when, from where. Essential for security investigation.

### 83. What is AWS IAM Access Analyzer?
**Answer:** Automated reasoning to identify unintended access. Analyzers: external access (zone of trust), unused access. Findings: public access, cross-account, access from federated users. Policy generation from CloudTrail. Continuous monitoring.

### 84. What is policy generation?
**Answer:** IAM Access Analyzer generates policies from CloudTrail logs. Analyzes actual service usage → generates least-privilege policy. Review generated policy, refine, apply. Replaces guesswork with data-driven policies.

### 85. What is unused access analyzer?
**Answer:** IAM Access Analyzer feature. Identifies: unused roles, unused access keys, unused passwords, unused permissions. Recommendations for removal. Continuous monitoring. Helps maintain least privilege over time.

### 86. What is SCPs deny list vs allow list?
**Answer:** Deny list (default): FullAWSAccess SCP + deny specific actions. Easier to manage. Allow list: remove FullAWSAccess, explicitly allow needed services. More restrictive but harder to maintain. Most organizations use deny list.

### 87. What is SCP inheritance?
**Answer:** SCPs apply hierarchically: root → OU → sub-OU → account. Intersection of all levels. Account effective permissions = intersection of all ancestor SCPs. Deny at any level = denied. Doesn't affect management account.

### 88. What are SCP best practices?
**Answer:** Test in sandbox first. Use deny list approach. Protect security services (CloudTrail, Config, GuardDuty). Restrict regions. Prevent root account usage. Protect security roles. Deny certain instance types. Require encryption. Always have escape mechanism.

### 89. What is AWS Control Tower?
**Answer:** Multi-account governance framework. Automated landing zone setup. Guardrails: preventive (SCPs) and detective (Config rules). Account factory. Dashboard for compliance. Built on Organizations, IAM Identity Center, Config, CloudTrail.

### 90. What is an IAM policy condition operator?
**Answer:** String: StringEquals, StringLike (wildcards), StringNotEquals. Numeric: NumericEquals, NumericLessThan. Date: DateEquals, DateLessThan. Boolean: Bool. IP: IpAddress, NotIpAddress. ARN: ArnEquals, ArnLike. Null: Null (key exists check). ForAllValues/ForAnyValue for multi-value keys.

## Advanced Scenarios

### 91. What is privilege escalation prevention?
**Answer:** Prevent users from granting themselves higher permissions. Restrict: iam:CreatePolicy, iam:AttachRolePolicy, iam:PassRole. Use permission boundaries. SCP restrictions. Example: user can create roles only with specific permission boundary attached.

### 92. What is iam:PassRole?
**Answer:** Permission to pass IAM role to AWS service. Required when: launching EC2 with role, creating Lambda with execution role, CodePipeline service role. Controls which roles a user can assign. Critical for preventing privilege escalation.

### 93. What is iam:CreateServiceLinkedRole?
**Answer:** Permission to create service-linked roles. Some services auto-create these. If user lacks this permission, service actions may fail. Grant per-service: iam:CreateServiceLinkedRole with condition on iam:AWSServiceName.

### 94. What is cross-account resource sharing?
**Answer:** Methods: resource-based policies (S3, KMS, SNS), cross-account roles, AWS RAM (VPC subnets, Transit Gateway, etc.), IAM Identity Center. Resource-based: no role switch needed. Role-based: explicit AssumeRole required.

### 95. What is AWS RAM?
**Answer:** Resource Access Manager — share resources across accounts/organization. Shareable: VPC subnets, Transit Gateway, Route 53 Resolver rules, License Manager, Aurora clusters. No duplicate resources. Managed within Organizations.

### 96. What is a permission boundary use case?
**Answer:** Delegated administration: admin creates permission boundary, developers create their own roles within boundary. Boundary limits maximum permissions. Prevents escalation. Developer can't create role exceeding boundary. Organizational control.

### 97. What is STS regional endpoint?
**Answer:** STS has global endpoint (sts.amazonaws.com) and regional endpoints (sts.us-east-1.amazonaws.com). Regional: lower latency, log in region. Activate regional endpoints in IAM console. Best practice: use regional endpoints for resilience.

### 98. What is aws:PrincipalOrgID?
**Answer:** Condition key containing AWS Organization ID. Use in resource policies to restrict access to organization members only. Example: S3 bucket policy allowing access from any principal in your org. Simpler than listing all account IDs.

### 99. What is aws:PrincipalOrgPaths?
**Answer:** Condition key with full organization path. Format: o-orgid/r-rootid/ou-ouid/. Restrict by specific OU. More granular than PrincipalOrgID. Example: allow only from production OU. Powerful for organizational control.

### 100. What is IAM best practices summary?
**Answer:** 1) Lock root account with MFA. 2) One user per person. 3) Use groups for permissions. 4) Prefer roles over access keys. 5) Least privilege always. 6) Enable MFA. 7) Rotate credentials. 8) Use policy conditions. 9) Monitor with CloudTrail, Access Analyzer. 10) Use SCPs for guardrails. 11) Regular access reviews. 12) Automate compliance checks.

---
**Total: 100 AWS IAM Q&As**
