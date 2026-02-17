# TeamPanel - Тестовые Пользователи

## 🔐 Учётные данные

### SuperAdmin
| Поле | Значение |
|------|----------|
| Email | `admin@teampanel.local` |
| Password | `admin123` |
| Описание | Полный доступ ко всем функциям системы |

---

### Admin (Approvers)
| Email | Password | Name | Описание |
|-------|----------|------|----------|
| `admin1@teampanel.local` | `admin123` | Admin One | Аппрувер компенсаций (шаг 1) |
| `admin2@teampanel.local` | `admin123` | Admin Two | Аппрувер компенсаций (шаг 2) |
| `admin3@teampanel.local` | `admin123` | Admin Three | Аппрувер компенсаций (шаг 3) |

---

### Finance
| Поле | Значение |
|------|----------|
| Email | `finance@teampanel.local` |
| Password | `finance123` |
| Name | Finance Manager |
| Описание | Управление зарплатами, стоимость проектов, mark as paid |

---

### Project Manager
| Поле | Значение |
|------|----------|
| Email | `pm@teampanel.local` |
| Password | `pm123` |
| Name | Project Manager |
| Описание | Управление проектами и задачами |

---

### Employees
| Email | Password | Name | Salary |
|-------|----------|------|--------|
| `employee1@teampanel.local` | `emp123` | John Developer | $5000 |
| `employee2@teampanel.local` | `emp123` | Jane Designer | $4500 |
| `employee3@teampanel.local` | `emp123` | Bob Tester | $4000 |
| `employee4@teampanel.local` | `emp123` | Alice Analyst | $5500 |

---

## 📊 Тестовые Данные

### Проекты
| Код | Название | Валюта |
|-----|----------|--------|
| WEB-001 | Website Redesign | USD |
| MOB-001 | Mobile App | USD |
| API-001 | API Development | USD |
| DATA-001 | Data Migration | USD |

### Компенсации (создаются автоматически)
| Статус | Сумма | Категория | Сотрудник |
|--------|-------|-----------|-----------|
| Pending | $150.00 | Transport | John Developer |
| Approved 1/3 | $299.99 | Equipment | Jane Designer |
| Approved 2/3 | $89.50 | Meals | Bob Tester |
| Approved 3/3 | $499.00 | Software | Alice Analyst |
| Rejected | $1500.00 | Other | John Developer |

### Задачи
- 9 задач с разными статусами (Backlog, To Do, In Progress, In Review, Done, Blocked)
- Time logs для первых 5 задач

### Weekly Reports
- 3 отчёта за текущую неделю
- 2 в статусе Submitted, 1 в Draft

---

## 🚀 Быстрый вход

```
SuperAdmin: admin@teampanel.local / admin123
Admin1:     admin1@teampanel.local / admin123
Finance:    finance@teampanel.local / finance123
PM:         pm@teampanel.local / pm123
Employee:   employee1@teampanel.local / emp123
```

---

## 📝 Примечания

1. **Все пароли** содержат `123` для удобства тестирования
2. **В production** используйте надёжные пароли!
3. **Смена пароля** доступна в профиле пользователя
4. **Данные создаются** автоматически при первом запуске Docker

---

**Дата:** 17 февраля 2026  
**Версия:** 0.1.0
