# GYM MANAGEMENT SYSTEM

## API Endpoints

### Authentication

### Endpoint 1: User Login

**1. Description**  
Authenticates a user using email and password. Email is the username. An inactive account must not receive an authenticated session/token.

**2. HTTP Method**  
`POST`

**3. URL**  
`/api/v1/auth/login`

**4. Authentication**  
Not required.

**5. Permissions**  
All four roles may sign in. Inactive accounts are denied. A caller cannot sign in as another role by supplying a role field.

**7. Request Body**

| Field | Type | Required | Description / validation |
|---|---|---:|---|
| `email` | string | Yes | Unique account email; valid email format. |
| `password` | string | Yes | Plaintext credential sent over HTTPS; compared with stored password hash. |

```json
{
  "email": "trainee@example.com",
  "password": "UserSuppliedSecret"
}
```

**8. Query Parameters**  
None.

**9. Success Response** — `200 OK`

```json
{
  "data": {
    "access_token": "<opaque-access-token>",
    "token_type": "Bearer",
    "user": {
      "id": 501,
      "email": "trainee@example.com",
      "full_name": "Ahmad Khaled",
      "role": "TRAINEE",
      "is_active": true
    }
  }
}
```

Token format and lifetime are intentionally not finalized because the source does not select an authentication mechanism.

**10. Error Responses**

- `401 INVALID_CREDENTIALS`: email or password is incorrect.
- `403 ACCOUNT_INACTIVE`: the account exists but is suspended.
- `429 RATE_LIMITED`: five consecutive failed attempts trigger a 15-minute restriction, as required by `NFR-SEC-04`.

```json
{
  "error": {
    "code": "ACCOUNT_INACTIVE",
    "message": "This account is suspended. Contact the club administration.",
    "details": []
  },
  "meta": { "request_id": "req_login_001" }
}
```

---

### Endpoint 2: Change Own Password

**1. Description**  
Allows a trainee to change the password of their own account after signing in. This is not a forgotten-password flow.

**2. HTTP Method**  
`POST`

**3. URL**  
`/api/v1/auth/password/change`

**4. Authentication**  
Required.

**5. Permissions**  
`TRAINEE` only. A trainee may change only their own password. Other roles are not granted this operation by the analysis.

**7. Request Body**

| Field | Type | Required | Description / validation |
|---|---|---:|---|
| `current_password` | string | Proposed yes | Current credential; use is a security design proposal, not explicitly specified in the source. |
| `new_password` | string | Yes | New plaintext credential; policy remains to be defined. |
| `confirm_new_password` | string | Yes | Must equal `new_password`. |

```json
{
  "current_password": "CurrentSecret",
  "new_password": "NewSecret",
  "confirm_new_password": "NewSecret"
}
```

**8. Query Parameters**  
None.

**9. Success Response** — `200 OK`

```json
{
  "data": {
    "message": "Password changed successfully."
  }
}
```

**10. Error Responses**  
`400 VALIDATION_ERROR` for mismatched confirmation or password policy failure; `401 INVALID_CURRENT_PASSWORD`; `403 FORBIDDEN` for non-trainee roles.

---

### User Management

### Endpoint 3: List Employees

**1. Description**  
Returns employee account records for manager administration.

**2. HTTP Method** `GET`

**3. URL** `/api/v1/employees`

**4. Authentication** Required.

**5. Permissions** `MANAGER` only. Other roles are denied.

**7. Request Body** None.

**8. Query Parameters** `page`, `page_size`; optional `is_active=true|false`; optional `search` (proposed search over name/email/phone; see Section 15).

**9. Success Response** — `200 OK`

```json
{
  "data": [
    {
      "id": 701,
      "email": "employee1@example.com",
      "full_name": "Rana Ali",
      "phone": "+963944000701",
      "role": "EMPLOYEE",
      "is_active": true,
      "created_at": "2026-12-01T09:00:00Z",
      "updated_at": "2026-12-01T09:00:00Z"
    }
  ],
  "pagination": { "page": 1, "page_size": 20, "total_items": 1, "total_pages": 1 }
}
```

**10. Error Responses** `401`, `403`, `400` for invalid filters.

---

### Endpoint 4: Create Employee Account

**1. Description**  
Creates an employee account. The source specifies that only a manager can create employee accounts.

**2. HTTP Method** `POST`

**3. URL** `/api/v1/employees`

**4. Authentication** Required.

**5. Permissions** `MANAGER` only.

**7. Request Body**

| Field | Type | Required | Description / validation |
|---|---|---:|---|
| `full_name` | string | Yes | 1-255 characters. |
| `email` | string | Yes | Valid and globally unique; becomes login username. |
| `phone` | string | Yes | Required and globally unique. |
| `initial_password` | string | Provisional | Required by `users.password NOT NULL`; the source does not define who chooses/provides staff credentials or how they are delivered. |

```json
{
  "full_name": "Rana Ali",
  "email": "rana.ali@example.com",
  "phone": "+963944000701",
  "initial_password": "TemporarySecret"
}
```

**8. Query Parameters** None.

**9. Success Response** — `201 CREATED`

```json
{
  "data": {
    "id": 701,
    "email": "rana.ali@example.com",
    "full_name": "Rana Ali",
    "phone": "+963944000701",
    "role": "EMPLOYEE",
    "is_active": true,
    "created_at": "2026-12-12T13:00:00Z"
  }
}
```

**10. Error Responses** `400 VALIDATION_ERROR` for required/invalid fields; `409 DUPLICATE_RESOURCE` for an email or phone already used; `403` for non-manager access.

---

### Endpoint 5: Retrieve Employee Details

**1. Description** Returns one employee account.

**2. HTTP Method** `GET`

**3. URL** `/api/v1/employees/{employee_id}`

**4. Authentication** Required.

**5. Permissions** `MANAGER` only. `{employee_id}` is `users.id` for an employee.

**7. Request Body** None.

**8. Query Parameters** None.

**9. Success Response** — `200 OK`

```json
{
  "data": {
    "id": 701,
    "email": "rana.ali@example.com",
    "full_name": "Rana Ali",
    "phone": "+963944000701",
    "role": "EMPLOYEE",
    "is_active": true,
    "created_at": "2026-12-01T09:00:00Z",
    "updated_at": "2026-12-01T09:00:00Z"
  }
}
```

**10. Error Responses** `404 NOT_FOUND` if missing or not an employee; `403 FORBIDDEN` for other roles.

---

### Endpoint 6: Update Employee Personal Data

**1. Description** Updates an employee's name, email, or phone.

**2. HTTP Method** `PATCH`

**3. URL** `/api/v1/employees/{employee_id}/update/`

**4. Authentication** Required.

**5. Permissions** `MANAGER` only.

**7. Request Body** At least one field is required.

| Field | Type | Required | Description / validation |
|---|---|---:|---|
| `full_name` | string | Optional | 1-255 characters. |
| `email` | string | Optional | Valid format; globally unique except for this account. |
| `phone` | string | Optional | Globally unique except for this account. |

```json
{
  "full_name": "Rana Ali Ahmad",
  "phone": "+963944000702"
}
```

**8. Query Parameters** None.

**9. Success Response** — `200 OK`

```json
{
  "data": {
    "id": 701,
    "email": "rana.ali@example.com",
    "full_name": "Rana Ali Ahmad",
    "phone": "+963944000702",
    "role": "EMPLOYEE",
    "is_active": true,
    "updated_at": "2026-12-12T13:10:00Z"
  }
}
```

**10. Error Responses** `400 VALIDATION_ERROR`; `404` if not an employee; `409 DUPLICATE_RESOURCE`; `403` for non-manager access.

---

### Endpoint 7: Suspend Employee Account

**1. Description** Suspends an employee account without deleting it.

**2. HTTP Method** `POST`

**3. URL** `/api/v1/employees/{employee_id}/deactivation`

**4. Authentication** Required.

**5. Permissions** `MANAGER` only.

**7. Request Body** None.

**8. Query Parameters** None.

**9. Success Response** — `200 OK`

```json
{
  "data": {
    "employee_id": 701,
    "is_active": false,
    "deactivated_at": "2026-12-12T13:15:00Z",
    "deactivated_by": 500
  }
}
```

**10. Error Responses** `404 NOT_FOUND`; `409 STATE_CONFLICT` if already inactive; `403 FORBIDDEN` for non-manager access.

---

### Endpoint 8: Reactivate Employee Account

**1. Description** Reactivates a previously suspended employee account.

**2. HTTP Method** `POST`

**3. URL** `/api/v1/employees/{employee_id}/reactivation`

**4. Authentication** Required.

**5. Permissions** `MANAGER` only.

**7. Request Body** None.

**8. Query Parameters** None.

**9. Success Response** — `200 OK`

```json
{
  "data": {
    "employee_id": 701,
    "is_active": true,
    "reactivated_at": "2026-12-12T13:20:00Z",
    "reactivated_by": 500
  }
}
```

**10. Error Responses** `404 NOT_FOUND`; `409 STATE_CONFLICT` if already active; `403 FORBIDDEN` for non-manager access.

---

### Trainee Management

### Endpoint 9: Register New Trainee with Initial Subscription and Payment

**1. Description**  
Creates a trainee account and profile, assigns an active trainer, creates the initial subscription using an active subscription type, and records the full manual payment. These steps form one atomic business transaction and must not be split into separate client requests.

**2. HTTP Method** `POST`

**3. URL** `/api/v1/trainees`

**4. Authentication** Required.

**5. Permissions** `EMPLOYEE` only. Managers, trainers, and trainees are denied.

**7. Request Body**

| Field | Type | Required | Description / validation |
|---|---|---:|---|
| `full_name` | string | Yes | 1-255 characters. |
| `email` | string | Yes | Valid, globally unique; login username. |
| `phone` | string | Yes | Required, globally unique. |
| `initial_password` | string | Yes | Password entered by employee at registration; policy to be confirmed. |
| `trainer_id` | integer | Yes | Existing `trainers.id`; trainer must be active. |
| `subscription_type_id` | integer | Yes | Existing active subscription type. |
| `payment_amount` | decimal string | Yes | Must equal the current subscription-type price in full; greater than zero. No payment method is accepted. |

```json
{
  "full_name": "Ahmad Khaled",
  "email": "ahmad.khaled@example.com",
  "phone": "+963933000501",
  "initial_password": "TraineeInitialSecret",
  "trainer_id": 301,
  "subscription_type_id": 12,
  "payment_amount": "750000.00"
}
```

**8. Query Parameters** None.

**9. Success Response** — `201 CREATED`

```json
{
  "data": {
    "trainee": {
      "id": 501,
      "user_id": 801,
      "full_name": "Ahmad Khaled",
      "email": "ahmad.khaled@example.com",
      "phone": "+963933000501",
      "is_active": true
    },
    "trainer_assignment": {
      "id": 9001,
      "trainer_id": 301,
      "assigned_at": "2026-12-12T13:30:00Z"
    },
    "subscription": {
      "id": 10001,
      "subscription_type_id": 12,
      "type_name": "Monthly Plan",
      "duration_months": 1,
      "price": "750000.00",
      "start_date": "2026-12-12",
      "end_date": "2027-01-12",
      "status": "ACTIVE"
    },
    "payment": {
      "id": 11001,
      "amount": "750000.00",
      "payment_date": "2026-12-12T13:30:00Z"
    }
  }
}
```

**10. Error Responses**

- `400 VALIDATION_ERROR`: missing trainer, missing fields, invalid data, or payment amount does not equal the current price.
- `404 NOT_FOUND`: trainer or subscription type does not exist.
- `409 DUPLICATE_RESOURCE`: email or phone already exists.
- `409 STATE_CONFLICT`: selected trainer is inactive or subscription type is inactive.
- `403 FORBIDDEN`: caller is not an employee.
- `500 INTERNAL_ERROR`: any unexpected failure; all writes must roll back.

---

### Endpoint 10: List Trainees

**1. Description**  
Returns trainee records according to the caller's role. Employees and managers can browse all trainees. A trainer receives only currently assigned trainees.

**2. HTTP Method** `GET`

**3. URL** `/api/v1/trainees`

**4. Authentication** Required.

**5. Permissions** `MANAGER`, `EMPLOYEE`, `TRAINER`. Trainees use the self-profile endpoint.

**7. Request Body** None.

**8. Query Parameters** `page`, `page_size`; optional `is_active`; optional `subscription_status=UPCOMING|ACTIVE|EXPIRED`; optional `trainer_id` for manager/employee filtering; optional `search` (proposed name/email/phone search).

**9. Success Response** — `200 OK`

```json
{
  "data": [
    {
      "id": 501,
      "full_name": "Ahmad Khaled",
      "email": "ahmad.khaled@example.com",
      "phone": "+963933000501",
      "account_is_active": true,
      "current_trainer": { "id": 301, "full_name": "Omar Samir" },
      "current_subscription": { "status": "ACTIVE", "end_date": "2027-01-12" }
    }
  ],
  "pagination": { "page": 1, "page_size": 20, "total_items": 1, "total_pages": 1 }
}
```

**10. Error Responses** `400` invalid filters; `401`; `403` for trainees; trainer scope is enforced server-side and cannot be widened with query parameters.

---

### Endpoint 11: Retrieve Trainee Details

**1. Description** Returns one trainee's personal data and limited current relationship summaries.

**2. HTTP Method** `GET`

**3. URL** `/api/v1/trainees/{trainee_id}`

**4. Authentication** Required.

**5. Permissions** `MANAGER`, `EMPLOYEE`, or the trainer currently assigned to this trainee. The trainee uses `/trainees/me`.

**7. Request Body** None.

**8. Query Parameters** None.

**9. Success Response** — `200 OK`

```json
{
  "data": {
    "id": 501,
    "user_id": 801,
    "full_name": "Ahmad Khaled",
    "email": "ahmad.khaled@example.com",
    "phone": "+963933000501",
    "account_is_active": true,
    "current_trainer": { "id": 301, "full_name": "Omar Samir", "email": "omar@example.com" },
    "current_subscription": { "status": "ACTIVE", "end_date": "2027-01-12" }
  }
}
```

**10. Error Responses** `404` when the record is missing or outside trainer scope; `403` for trainee role attempting to access another ID.

---

### Endpoint 12: Retrieve Own Trainee Profile

**1. Description** Returns the authenticated trainee's personal data and current trainer details.

**2. HTTP Method** `GET`

**3. URL** `/api/v1/trainees/me`

**4. Authentication** Required.

**5. Permissions** `TRAINEE` only; profile is resolved from the authenticated user, not from a client-supplied ID.

**7. Request Body** None.

**8. Query Parameters** None.

**9. Success Response** — `200 OK`

```json
{
  "data": {
    "id": 501,
    "full_name": "Ahmad Khaled",
    "email": "ahmad.khaled@example.com",
    "phone": "+963933000501",
    "account_is_active": true,
    "current_trainer": {
      "id": 301,
      "full_name": "Omar Samir",
      "email": "omar@example.com",
      "phone": "+963944000301"
    },
    "current_subscription": { "status": "ACTIVE", "end_date": "2027-01-12" }
  }
}
```

**10. Error Responses** `401`; `404` if the authenticated user has no trainee profile; `403` for other roles.

---

### Endpoint 13: Update Trainee Personal Data

**1. Description** Allows an employee to update a trainee's name, email, or phone.

**2. HTTP Method** `PATCH`

**3. URL** `/api/v1/trainees/{trainee_id}`

**4. Authentication** Required.

**5. Permissions** `EMPLOYEE` only. Managers, trainers, and trainees are denied.

**7. Request Body** At least one field is required.

| Field | Type | Required | Description / validation |
|---|---|---:|---|
| `full_name` | string | Optional | 1-255 characters. |
| `email` | string | Optional | Valid email; unique across all users. |
| `phone` | string | Optional | Unique across all users. |

```json
{
  "email": "ahmad.khaled.new@example.com",
  "phone": "+963933000502"
}
```

**8. Query Parameters** None.

**9. Success Response** — `200 OK`

```json
{
  "data": {
    "id": 501,
    "full_name": "Ahmad Khaled",
    "email": "ahmad.khaled.new@example.com",
    "phone": "+963933000502",
    "account_is_active": true
  }
}
```

**10. Error Responses** `400 VALIDATION_ERROR`; `404`; `409 DUPLICATE_RESOURCE`; `403 FORBIDDEN`.

---

### Endpoint 14: Suspend Trainee Account

**1. Description** Suspends a trainee's account while retaining all associated records.

**2. HTTP Method** `POST`

**3. URL** `/api/v1/trainees/{trainee_id}/deactivation`

**4. Authentication** Required.

**5. Permissions** `EMPLOYEE` only.

**7. Request Body** None.

**8. Query Parameters** None.

**9. Success Response** — `200 OK`

```json
{
  "data": {
    "trainee_id": 501,
    "account_is_active": false,
    "deactivated_at": "2026-12-12T14:00:00Z",
    "deactivated_by": 702
  }
}
```

**10. Error Responses** `404`; `409 STATE_CONFLICT` if already inactive; `403` for other roles.

---

### Endpoint 15: Reactivate Trainee Account

**1. Description** Reactivates a suspended trainee account.

**2. HTTP Method** `POST`

**3. URL** `/api/v1/trainees/{trainee_id}/reactivation`

**4. Authentication** Required.

**5. Permissions** `EMPLOYEE` only.

**7. Request Body** None.

**8. Query Parameters** None.

**9. Success Response** — `200 OK`

```json
{
  "data": {
    "trainee_id": 501,
    "account_is_active": true,
    "reactivated_at": "2026-12-12T14:10:00Z",
    "reactivated_by": 702
  }
}
```

**10. Error Responses** `404`; `409 STATE_CONFLICT` if already active; `403` for other roles.

---

### Endpoint 16: Reset Trainee Password

**1. Description** Allows an employee to set a new password for a trainee who has forgotten the current password.

**2. HTTP Method** `POST`

**3. URL** `/api/v1/trainees/{trainee_id}/password-reset`

**4. Authentication** Required.

**5. Permissions** `EMPLOYEE` only; the target must be a trainee.

**7. Request Body**

| Field | Type | Required | Description / validation |
|---|---|---:|---|
| `new_password` | string | Yes | New password; complexity rules remain to be specified. |
| `confirm_new_password` | string | Yes | Must equal `new_password`. |

```json
{
  "new_password": "ResetSecret123",
  "confirm_new_password": "ResetSecret123"
}
```

**8. Query Parameters** None.

**9. Success Response** — `200 OK`

```json
{
  "data": {
    "trainee_id": 501,
    "message": "Trainee password has been reset."
  }
}
```

**10. Error Responses** `400 VALIDATION_ERROR`; `404`; `403 FORBIDDEN`.

---

### Trainer Management

### Endpoint 17: List Trainers

**1. Description** Returns trainer records for administration and for employee selection when assigning a trainer.

**2. HTTP Method** `GET`

**3. URL** `/api/v1/trainers`

**4. Authentication** Required.

**5. Permissions** `MANAGER` and `EMPLOYEE`. Trainers use their own summary endpoint; trainees see their trainer through their own profile.

**7. Request Body** None.

**8. Query Parameters** `page`, `page_size`; optional `is_active`; optional `search` (proposed name/email/phone search).

**9. Success Response** — `200 OK`

```json
{
  "data": [
    {
      "id": 301,
      "user_id": 601,
      "full_name": "Omar Samir",
      "email": "omar@example.com",
      "phone": "+963944000301",
      "is_active": true,
      "assigned_trainee_count": 18
    }
  ],
  "pagination": { "page": 1, "page_size": 20, "total_items": 1, "total_pages": 1 }
}
```

**10. Error Responses** `400`; `401`; `403` for trainer/trainee roles.

---

### Endpoint 18: Create Trainer Account

**1. Description** Creates a trainer user and its one-to-one trainer profile.

**2. HTTP Method** `POST`

**3. URL** `/api/v1/trainers`

**4. Authentication** Required.

**5. Permissions** `MANAGER` only.

**7. Request Body**

| Field | Type | Required | Description / validation |
|---|---|---:|---|
| `full_name` | string | Yes | 1-255 characters. |
| `email` | string | Yes | Valid and globally unique. |
| `phone` | string | Yes | Required and globally unique. |
| `initial_password` | string | Provisional | Required by `users.password NOT NULL`; credential provisioning for employees/trainers is not specified in the analysis. |

```json
{
  "full_name": "Omar Samir",
  "email": "omar@example.com",
  "phone": "+963944000301",
  "initial_password": "TemporaryTrainerSecret"
}
```

**8. Query Parameters** None.

**9. Success Response** — `201 CREATED`

```json
{
  "data": {
    "id": 301,
    "user_id": 601,
    "full_name": "Omar Samir",
    "email": "omar@example.com",
    "phone": "+963944000301",
    "role": "TRAINER",
    "is_active": true
  }
}
```

**10. Error Responses** `400`; `409 DUPLICATE_RESOURCE`; `403` for non-manager access.

---

### Endpoint 19: Retrieve Trainer Details

**1. Description** Returns one trainer's profile and assigned trainee count.

**2. HTTP Method** `GET`

**3. URL** `/api/v1/trainers/{trainer_id}`

**4. Authentication** Required.

**5. Permissions** `MANAGER` and `EMPLOYEE` only.

**7. Request Body** None.

**8. Query Parameters** None.

**9. Success Response** — `200 OK`

```json
{
  "data": {
    "id": 301,
    "user_id": 601,
    "full_name": "Omar Samir",
    "email": "omar@example.com",
    "phone": "+963944000301",
    "is_active": true,
    "assigned_trainee_count": 18
  }
}
```

**10. Error Responses** `404`; `403` for trainer/trainee access.

---

### Endpoint 20: Update Trainer Personal Data

**1. Description** Updates trainer name, email, or phone.

**2. HTTP Method** `PATCH`

**3. URL** `/api/v1/trainers/{trainer_id}`

**4. Authentication** Required.

**5. Permissions** `MANAGER` only.

**7. Request Body**

| Field | Type | Required | Description / validation |
|---|---|---:|---|
| `full_name` | string | Optional | 1-255 characters. |
| `email` | string | Optional | Valid and globally unique except for this user. |
| `phone` | string | Optional | Globally unique except for this user. |

```json
{ "full_name": "Omar Samir Hassan" }
```

**8. Query Parameters** None.

**9. Success Response** — `200 OK`

```json
{
  "data": {
    "id": 301,
    "user_id": 601,
    "full_name": "Omar Samir Hassan",
    "email": "omar@example.com",
    "phone": "+963944000301",
    "is_active": true
  }
}
```

**10. Error Responses** `400`; `404`; `409 DUPLICATE_RESOURCE`; `403`.

---

### Endpoint 21: Start Trainer Deactivation Workflow

**1. Description**  
The manager initiates deactivation of an active trainer. If trainees are assigned, the trainer remains active while the workflow is pending reassignment. The employee later completes the bulk reassignment.

**2. HTTP Method** `POST`

**3. URL** `/api/v1/trainers/{trainer_id}/deactivation-requests`

**4. Authentication** Required.

**5. Permissions** `MANAGER` only. An employee cannot initiate the process; a trainer cannot deactivate themselves through this API.

**7. Request Body** None.

**8. Query Parameters** None.

**9. Success Response** — `202 ACCEPTED`

```json
{
  "data": {
    "trainer_id": 301,
    "deactivation_status": "PENDING_REASSIGNMENT",
    "assigned_trainee_count": 18,
    "requested_at": "2026-12-12T14:30:00Z",
    "requested_by": 500
  }
}
```

If there are no assigned trainees, immediate deactivation behavior is not conclusively defined by the source and must be settled before implementation.

**10. Error Responses** `404`; `409 STATE_CONFLICT` if the trainer is already inactive or already pending; `403` for non-manager access.

---

### Endpoint 22: List Trainees Assigned to a Trainer

**1. Description** Returns the current trainees assigned to the selected trainer, used for trainer supervision and the reassignment workflow.

**2. HTTP Method** `GET`

**3. URL** `/api/v1/trainers/{trainer_id}/trainees`

**4. Authentication** Required.

**5. Permissions** `MANAGER`, `EMPLOYEE`, or the trainer whose own ID matches `{trainer_id}`. Other trainers are denied.

**7. Request Body** None.

**8. Query Parameters** `page`, `page_size`; optional `search`; optional `account_is_active`.

**9. Success Response** — `200 OK`

```json
{
  "data": [
    {
      "trainee_id": 501,
      "full_name": "Ahmad Khaled",
      "email": "ahmad.khaled@example.com",
      "phone": "+963933000501",
      "subscription_status": "ACTIVE",
      "subscription_end_date": "2027-01-11"
    }
  ],
  "pagination": { "page": 1, "page_size": 20, "total_items": 18, "total_pages": 1 }
}
```

**10. Error Responses** `404` for missing/out-of-scope trainer; `403` for trainee role.

---

### Endpoint 23: Complete Bulk Trainer Reassignment and Deactivate Previous Trainer

**1. Description**  
Moves every currently assigned trainee from the outgoing trainer to one selected active replacement trainer. On success, the previous assignments are closed, new assignment rows are created, and the outgoing trainer is deactivated. All changes are atomic.

**2. HTTP Method** `POST`

**3. URL** `/api/v1/trainers/{trainer_id}/reassignments`

**4. Authentication** Required.

**5. Permissions** `EMPLOYEE` only. The outgoing trainer must have a pending deactivation request initiated by a manager. The manager cannot execute the transfer.

**7. Request Body**

| Field | Type | Required | Description / validation |
|---|---|---:|---|
| `replacement_trainer_id` | integer | Yes | `trainers.id` of one active trainer. All trainees must move to this same trainer. It must not be the outgoing trainer. |

```json
{
  "replacement_trainer_id": 302
}
```

**8. Query Parameters** None.

**9. Success Response** — `200 OK`

```json
{
  "data": {
    "previous_trainer_id": 301,
    "replacement_trainer_id": 302,
    "transferred_trainee_count": 18,
    "trainer_is_active": false,
    "completed_at": "2026-12-12T14:45:00Z",
    "transfers": [
      {
        "trainee_id": 501,
        "previous_trainer_id": 301,
        "new_trainer_id": 302,
        "assigned_at": "2026-12-12T14:45:00Z"
      }
    ]
  }
}
```

**10. Error Responses**

- `404 NOT_FOUND`: outgoing or replacement trainer not found.
- `409 STATE_CONFLICT`: no pending deactivation workflow, outgoing trainer not active, replacement trainer inactive, or no longer valid assignment set.
- `400 VALIDATION_ERROR`: missing replacement ID or malformed input.
- `500 INTERNAL_ERROR`: any transfer failure; all assignment changes must roll back and the previous trainer must remain active.

---

### Endpoint 24: Reactivate Trainer Account

**1. Description** Reactivates a previously suspended trainer.

**2. HTTP Method** `POST`

**3. URL** `/api/v1/trainers/{trainer_id}/reactivation`

**4. Authentication** Required.

**5. Permissions** `MANAGER` only.

**7. Request Body** None.

**8. Query Parameters** None.

**9. Success Response** — `200 OK`

```json
{
  "data": {
    "trainer_id": 301,
    "is_active": true,
    "reactivated_at": "2026-12-13T08:00:00Z",
    "reactivated_by": 500
  }
}
```

**10. Error Responses** `404`; `409 STATE_CONFLICT` if already active or deactivation is still pending; `403`.

---

### Endpoint 25: Trainer Self Summary

**1. Description** Returns the authenticated trainer's own profile summary and current assigned-trainee count.

**2. HTTP Method** `GET`

**3. URL** `/api/v1/trainers/me/summary`

**4. Authentication** Required.

**5. Permissions** `TRAINER` only.

**7. Request Body** None.

**8. Query Parameters** None.

**9. Success Response** — `200 OK`

```json
{
  "data": {
    "trainer_id": 301,
    "full_name": "Omar Samir",
    "is_active": true,
    "assigned_trainee_count": 18
  }
}
```

**10. Error Responses** `401`; `404` if no trainer profile; `403` for other roles.

---

### Endpoint 26: Read Trainee Trainer-Assignment History

**1. Description** Returns the current and previous trainer assignments for a trainee, preserving the old/new trainer relationship and assignment dates.

**2. HTTP Method** `GET`

**3. URL** `/api/v1/trainees/{trainee_id}/trainer-history`

**4. Authentication** Required.

**5. Permissions** `MANAGER`, `EMPLOYEE`, or the trainee who owns the record. Trainer access to previous trainers is not explicitly granted in the source and is excluded pending confirmation.

**7. Request Body** None.

**8. Query Parameters** `page`, `page_size`.

**9. Success Response** — `200 OK`

```json
{
  "data": [
    {
      "assignment_id": 9001,
      "trainer_id": 301,
      "trainer_name": "Omar Samir",
      "assigned_at": "2026-11-01T09:00:00Z",
      "ended_at": "2026-12-12T14:45:00Z",
      "is_current": false
    },
    {
      "assignment_id": 9101,
      "trainer_id": 302,
      "trainer_name": "Sara Nabil",
      "assigned_at": "2026-12-12T14:45:00Z",
      "ended_at": null,
      "is_current": true
    }
  ],
  "pagination": { "page": 1, "page_size": 20, "total_items": 2, "total_pages": 1 }
}
```

**10. Error Responses** `404` for missing or non-owned trainee; `403` for trainer access or other roles.

---

### Subscription Management

### Endpoint 27: List Subscription Types

**1. Description** Returns subscription types and their activation states for employee selection and manager administration.

**2. HTTP Method** `GET`

**3. URL** `/api/v1/subscription-types`

**4. Authentication** Required.

**5. Permissions** `MANAGER`, `EMPLOYEE`.

**7. Request Body** None.

**8. Query Parameters** `page`, `page_size`; optional `is_active=true|false`; optional `search` (proposed name search).

**9. Success Response** — `200 OK`

```json
{
  "data": [
    {
      "id": 12,
      "name": "Monthly Plan",
      "duration_months": 1,
      "price": "750000.00",
      "is_active": true,
      "created_at": "2026-10-01T08:00:00Z",
      "updated_at": "2026-12-01T08:00:00Z"
    }
  ],
  "pagination": { "page": 1, "page_size": 20, "total_items": 1, "total_pages": 1 }
}
```

**10. Error Responses** `400`; `401`; `403` for trainer/trainee roles.

---

### Endpoint 28: Create Subscription Type

**1. Description** Creates a subscription type.

**2. HTTP Method** `POST`

**3. URL** `/api/v1/subscription-types`

**4. Authentication** Required.

**5. Permissions** `MANAGER` only.

**7. Request Body**

| Field | Type | Required | Description / validation |
|---|---|---:|---|
| `name` | string | Yes | 1-100 characters; unique. |
| `duration_months` | integer | Yes | Exactly one of `1`, `3`, `6`, `12`. |
| `price` | decimal string | Yes | Greater than zero; maximum precision `DECIMAL(10,2)`. |

```json
{
  "name": "Quarterly Plan",
  "duration_months": 3,
  "price": "2100000.00"
}
```

**8. Query Parameters** None.

**9. Success Response** — `201 CREATED`

```json
{
  "data": {
    "id": 13,
    "name": "Quarterly Plan",
    "duration_months": 3,
    "price": "2100000.00",
    "is_active": true,
    "created_at": "2026-12-12T15:00:00Z",
    "updated_at": "2026-12-12T15:00:00Z"
  }
}
```

**10. Error Responses** `400 VALIDATION_ERROR`; `409 DUPLICATE_RESOURCE` for duplicate name; `403` for non-manager.

---

### Endpoint 29: Update Subscription Type

**1. Description** Updates a subscription type's name, duration, price, or activation state.

**2. HTTP Method** `PATCH`

**3. URL** `/api/v1/subscription-types/{subscription_type_id}`

**4. Authentication** Required.

**5. Permissions** `MANAGER` only.

**7. Request Body** At least one field is required.

| Field | Type | Required | Description / validation |
|---|---|---:|---|
| `name` | string | Optional | 1-100 characters; unique. |
| `duration_months` | integer | Optional | One of `1`, `3`, `6`, `12`. |
| `price` | decimal string | Optional | Greater than zero; `DECIMAL(10,2)`. |
| `is_active` | boolean | Optional | `false` disables; `true` reactivates. |

```json
{
  "price": "2250000.00",
  "is_active": true
}
```

**8. Query Parameters** None.

**9. Success Response** — `200 OK`

```json
{
  "data": {
    "id": 13,
    "name": "Quarterly Plan",
    "duration_months": 3,
    "price": "2250000.00",
    "is_active": true,
    "updated_at": "2026-12-12T15:05:00Z"
  }
}
```

**10. Error Responses** `400`; `404`; `409 DUPLICATE_RESOURCE`; `403`.

---

### Endpoint 30: List All Subscription Records

**1. Description** Returns subscription records across the club for manager oversight.

**2. HTTP Method** `GET`

**3. URL** `/api/v1/subscriptions`

**4. Authentication** Required.

**5. Permissions** `MANAGER` only.

**7. Request Body** None.

**8. Query Parameters** `page`, `page_size`; optional `status=UPCOMING|ACTIVE|EXPIRED`; optional `trainee_id`; optional `from_date`, `to_date` for subscription dates.

**9. Success Response** — `200 OK`

```json
{
  "data": [
    {
      "id": 10001,
      "trainee_id": 501,
      "type_name": "Monthly Plan",
      "duration_months": 1,
      "price": "750000.00",
      "start_date": "2026-12-12",
      "end_date": "2027-01-12",
      "status": "ACTIVE"
    }
  ],
  "pagination": { "page": 1, "page_size": 20, "total_items": 1, "total_pages": 1 }
}
```

**10. Error Responses** `400`; `401`; `403` for other roles.

---

### Endpoint 31: Read a Trainee's Subscription History

**1. Description** Returns the selected trainee's previous, current, and upcoming subscription records.

**2. HTTP Method** `GET`

**3. URL** `/api/v1/trainees/{trainee_id}/subscriptions`

**4. Authentication** Required.

**5. Permissions** `MANAGER`, `EMPLOYEE`, or the trainee who owns the record. Trainers are explicitly excluded.

**7. Request Body** None.

**8. Query Parameters** `page`, `page_size`; optional `status`.

**9. Success Response** — `200 OK`

```json
{
  "data": [
    {
      "id": 10001,
      "type_name": "Monthly Plan",
      "duration_months": 1,
      "price": "750000.00",
      "start_date": "2026-12-12",
      "end_date": "2027-01-12",
      "status": "ACTIVE"
    },
    {
      "id": 9901,
      "type_name": "Monthly Plan",
      "duration_months": 1,
      "price": "700000.00",
      "start_date": "2026-10-01",
      "end_date": "2026-11-01",
      "status": "EXPIRED"
    }
  ],
  "pagination": { "page": 1, "page_size": 20, "total_items": 2, "total_pages": 1 }
}
```

**10. Error Responses** `404` for missing/non-owned trainee; `403` for trainer or unrelated role.

---

### Endpoint 32: Renew Trainee Subscription and Record Full Payment

**1. Description**  
Records a renewal payment and creates a new subscription record. The operation is atomic. It does not change the trainee's current trainer assignment or training-program history.

**2. HTTP Method** `POST`

**3. URL** `/api/v1/trainees/{trainee_id}/subscriptions`

**4. Authentication** Required.

**5. Permissions** `EMPLOYEE` only.

**7. Request Body**

| Field | Type | Required | Description / validation |
|---|---|---:|---|
| `subscription_type_id` | integer | Yes | Existing active subscription type. May differ from the previous type. |
| `payment_amount` | decimal string | Yes | Full amount; must equal the selected type's current price. |

```json
{
  "subscription_type_id": 13,
  "payment_amount": "2250000.00"
}
```

**8. Query Parameters** None.

**9. Success Response** — `201 CREATED`

```json
{
  "data": {
    "subscription": {
      "id": 10002,
      "trainee_id": 501,
      "type_name": "Quarterly Plan",
      "duration_months": 3,
      "price": "2250000.00",
      "start_date": "2027-01-13",
      "end_date": "2027-04-13",
      "status": "UPCOMING"
    },
    "payment": {
      "id": 11002,
      "amount": "2250000.00",
      "payment_date": "2026-12-12T15:20:00Z"
    }
  }
}
```

**10. Error Responses**

- `404`: trainee or subscription type not found.
- `400`: payment amount is missing, non-positive, or differs from the current price.
- `409`: trainee account inactive; selected type inactive; an upcoming subscription already exists; or invalid renewal state.
- `403`: caller is not an employee.
- `500`: transactional failure; neither payment nor subscription is committed.

---

### Payment Management

### Endpoint 33: List All Payments

**1. Description** Returns payment records across all trainees for manager financial review.

**2. HTTP Method** `GET`

**3. URL** `/api/v1/payments`

**4. Authentication** Required.

**5. Permissions** `MANAGER` only.

**7. Request Body** None.

**8. Query Parameters** `page`, `page_size`; optional `from_date`, `to_date` against current `payment_date`; optional `trainee_id`.

**9. Success Response** — `200 OK`

```json
{
  "data": [
    {
      "id": 11001,
      "trainee_id": 501,
      "trainee_name": "Ahmad Khaled",
      "subscription_id": 10001,
      "amount": "750000.00",
      "payment_date": "2026-12-12T13:30:00Z"
    }
  ],
  "pagination": { "page": 1, "page_size": 20, "total_items": 1, "total_pages": 1 }
}
```

**10. Error Responses** `400`; `401`; `403` for other roles.

---

### Endpoint 34: Read a Trainee's Payment History

**1. Description** Returns current payment values and dates for one trainee.

**2. HTTP Method** `GET`

**3. URL** `/api/v1/trainees/{trainee_id}/payments`

**4. Authentication** Required.

**5. Permissions** `MANAGER`, `EMPLOYEE`, or the trainee who owns the record. Trainers are denied.

**7. Request Body** None.

**8. Query Parameters** `page`, `page_size`; optional `from_date`, `to_date`.

**9. Success Response** — `200 OK`

```json
{
  "data": [
    {
      "id": 11001,
      "subscription_id": 10001,
      "amount": "750000.00",
      "payment_date": "2026-12-12T13:30:00Z"
    }
  ],
  "pagination": { "page": 1, "page_size": 20, "total_items": 1, "total_pages": 1 }
}
```

**10. Error Responses** `404` for missing/non-owned trainee; `403` for trainer or unrelated role.

---

### Endpoint 35: Correct a Trainee Payment

**1. Description**  
Corrects the amount and/or date of a payment. The URL is nested under the selected trainee to ensure the employee selects the trainee first and then a payment belonging to that trainee.

**2. HTTP Method** `PATCH`

**3. URL** `/api/v1/trainees/{trainee_id}/payments/{payment_id}`

**4. Authentication** Required.

**5. Permissions** `EMPLOYEE` only. Managers may read payment/correction history but cannot correct payments. Trainees and trainers cannot correct payments.

**7. Request Body** At least one field must be supplied.

| Field | Type | Required | Description / validation |
|---|---|---:|---|
| `amount` | decimal string | Optional | Greater than zero; after correction must equal the original `subscriptions.price` snapshot for the linked subscription. |
| `payment_date` | ISO 8601 timestamp | Optional | Corrected payment timestamp. Must not alter subscription start/end dates. |

```json
{
  "amount": "750000.00",
  "payment_date": "2026-12-12T13:25:00Z"
}
```

**8. Query Parameters** None.

**9. Success Response** — `200 OK`

```json
{
  "data": {
    "payment": {
      "id": 11001,
      "subscription_id": 10001,
      "amount": "750000.00",
      "payment_date": "2026-12-12T13:25:00Z"
    },
    "correction": {
      "id": 12001,
      "old_amount": "700000.00",
      "new_amount": "750000.00",
      "old_payment_date": "2026-12-12T13:30:00Z",
      "new_payment_date": "2026-12-12T13:25:00Z",
      "corrected_at": "2026-12-12T15:40:00Z",
      "employee_id": 702
    }
  }
}
```

**10. Error Responses**

- `400 VALIDATION_ERROR`: no correctable field supplied, amount is zero/negative, or corrected amount differs from the linked subscription's snapshotted price.
- `404 NOT_FOUND`: trainee or payment missing, or payment does not belong to the selected trainee.
- `409 STATE_CONFLICT`: payment is invalid for correction.
- `403 FORBIDDEN`: caller is not an employee.

---

### Endpoint 36: Read Payment Correction History

**1. Description** Returns the ordered correction history for one payment, including old/new values and the employee who performed each correction.

**2. HTTP Method** `GET`

**3. URL** `/api/v1/payments/{payment_id}/corrections`

**4. Authentication** Required.

**5. Permissions** `MANAGER` only. Employee and trainee access to the correction-history endpoint is not granted by the source; trainees explicitly cannot see old values or correction history.

**7. Request Body** None.

**8. Query Parameters** `page`, `page_size`, ordered by `corrected_at` ascending.

**9. Success Response** — `200 OK`

```json
{
  "data": [
    {
      "id": 12001,
      "payment_id": 11001,
      "employee_id": 702,
      "old_amount": "700000.00",
      "new_amount": "750000.00",
      "old_payment_date": "2026-12-12T13:30:00Z",
      "new_payment_date": "2026-12-12T13:25:00Z",
      "corrected_at": "2026-12-12T15:40:00Z"
    }
  ],
  "pagination": { "page": 1, "page_size": 20, "total_items": 1, "total_pages": 1 }
}
```

**10. Error Responses** `404`; `403` for non-manager access.

---

### Endpoint 37: Payment Summary for a Date Range

**1. Description**  
Returns total recorded payments for a requested period and monthly subtotals, supporting manager review of amounts received over a specified period.

**2. HTTP Method** `GET`

**3. URL** `/api/v1/payments/summary`

**4. Authentication** Required.

**5. Permissions** `MANAGER` only.

**7. Request Body** None.

**8. Query Parameters**

| Parameter | Type | Required | Description / validation |
|---|---|---:|---|
| `from_date` | date | Yes | Inclusive start date (`YYYY-MM-DD`). |
| `to_date` | date | Yes | Inclusive end date; must be on or after `from_date`. |

**9. Success Response** — `200 OK`

```json
{
  "data": {
    "from_date": "2026-11-01",
    "to_date": "2026-12-31",
    "total_amount": "15250000.00",
    "payment_count": 24,
    "monthly_totals": [
      { "month": "2026-11", "total_amount": "7250000.00", "payment_count": 12 },
      { "month": "2026-12", "total_amount": "8000000.00", "payment_count": 12 }
    ]
  }
}
```

**10. Error Responses** `400` for missing/invalid/reversed dates; `403` for non-manager access.

---

### Training Program Management

### Endpoint 38: List Training Program Versions for a Trainee

**1. Description** Returns the current and historical training-program versions for one trainee.

**2. HTTP Method** `GET`

**3. URL** `/api/v1/trainees/{trainee_id}/training-programs`

**4. Authentication** Required.

**5. Permissions** The currently assigned `TRAINER` or the owning `TRAINEE`. Managers and employees are not allowed to view training programs under the source analysis.

**7. Request Body** None.

**8. Query Parameters** `page`, `page_size`; optional `is_current=true|false`.

**9. Success Response** — `200 OK`

```json
{
  "data": [
    {
      "id": 2002,
      "version_number": 2,
      "start_date": "2026-12-01",
      "is_current": true,
      "created_at": "2026-12-01T10:00:00Z",
      "days": [
        {
          "id": 3002,
          "day_of_week": "MONDAY",
          "exercises": [
            { "id": 4002, "exercise_name": "Bench Press", "sets": 4, "repetitions": 10 }
          ]
        }
      ]
    },
    {
      "id": 2001,
      "version_number": 1,
      "start_date": "2026-11-01",
      "is_current": false,
      "created_at": "2026-11-01T10:00:00Z",
      "days": []
    }
  ],
  "pagination": { "page": 1, "page_size": 20, "total_items": 2, "total_pages": 1 }
}
```

**10. Error Responses** `404` if trainee is missing or trainer is no longer assigned; `403` for manager, employee, or unrelated trainer.

---

### Endpoint 39: Retrieve Current Training Program

**1. Description** Returns the trainee's current training-program version and indicates whether the trainee is currently eligible to use it.

**2. HTTP Method** `GET`

**3. URL** `/api/v1/trainees/{trainee_id}/training-programs/current`

**4. Authentication** Required.

**5. Permissions** Current assigned trainer or owning trainee. Managers and employees are denied.

**7. Request Body** None.

**8. Query Parameters** None.

**9. Success Response** — `200 OK`

```json
{
  "data": {
    "id": 2002,
    "trainee_id": 501,
    "version_number": 2,
    "start_date": "2026-12-01",
    "is_current": true,
    "is_usable": false,
    "usability_reason": "SUBSCRIPTION_EXPIRED",
    "days": [
      {
        "day_of_week": "MONDAY",
        "exercises": [
          { "exercise_name": "Bench Press", "sets": 4, "repetitions": 10 }
        ]
      }
    ]
  }
}
```

**10. Error Responses** `404` if no current program exists or resource is out of scope; `403` for manager/employee/unrelated trainer.

---

### Endpoint 40: Create Initial Training Program or Save a New Program Version

**1. Description**  
Creates the first training program for a trainee, or saves a revised complete version of the current program. Existing versions are immutable and retained. This endpoint is the only write path for training programs.

**2. HTTP Method** `POST`

**3. URL** `/api/v1/trainees/{trainee_id}/training-programs`

**4. Authentication** Required.

**5. Permissions** `TRAINER` only, and the trainee must currently be assigned to the authenticated trainer.

**7. Request Body**

| Field | Type | Required | Description / validation |
|---|---|---:|---|
| `days` | array | Yes | Complete set of training days for the new version. |
| `days[].day_of_week` | enum string | Yes | One of the seven actual weekdays; no duplicate day in this version. |
| `days[].exercises` | array | Yes | Exercise list for that day. |
| `days[].exercises[].exercise_name` | string | Yes | Manually entered name, maximum 255 characters. |
| `days[].exercises[].sets` | integer | Yes | Integer; positive lower bound is not specified in the source. |
| `days[].exercises[].repetitions` | integer | Yes | Integer; positive lower bound is not specified in the source. |

```json
{
  "days": [
    {
      "day_of_week": "SATURDAY",
      "exercises": [
        { "exercise_name": "Bench Press", "sets": 4, "repetitions": 10 },
        { "exercise_name": "Incline Dumbbell Press", "sets": 3, "repetitions": 12 }
      ]
    },
    {
      "day_of_week": "MONDAY",
      "exercises": [
        { "exercise_name": "Lat Pulldown", "sets": 4, "repetitions": 10 }
      ]
    }
  ]
}
```

**8. Query Parameters** None.

**9. Success Response** — `201 CREATED`

```json
{
  "data": {
    "id": 2003,
    "trainee_id": 501,
    "version_number": 3,
    "start_date": "2026-12-12",
    "is_current": true,
    "created_at": "2026-12-12T16:00:00Z",
    "days": [
      {
        "id": 3003,
        "day_of_week": "SATURDAY",
        "exercises": [
          { "id": 4003, "exercise_name": "Bench Press", "sets": 4, "repetitions": 10 },
          { "id": 4004, "exercise_name": "Incline Dumbbell Press", "sets": 3, "repetitions": 12 }
        ]
      }
    ]
  }
}
```

**10. Error Responses**

- `400 VALIDATION_ERROR`: duplicate weekday, missing field, invalid weekday, invalid integer, or malformed structure.
- `404 NOT_FOUND`: trainee missing or not assigned to this trainer.
- `409 STATE_CONFLICT`: trainee subscription is not active.
- `403 FORBIDDEN`: role is not trainer or trainer does not own current assignment.
- `500 INTERNAL_ERROR`: partial version creation must be rolled back.

---
