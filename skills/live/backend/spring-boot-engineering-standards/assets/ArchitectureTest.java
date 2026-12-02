package com.example.architecture; // adjust to the base package

import com.tngtech.archunit.core.importer.ImportOption;
import com.tngtech.archunit.junit.AnalyzeClasses;
import com.tngtech.archunit.junit.ArchTest;
import com.tngtech.archunit.lang.ArchRule;
import jakarta.persistence.Entity;              // javax.persistence on Boot 2
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.RestController;

import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.*;
import static com.tngtech.archunit.library.Architectures.layeredArchitecture;
import static com.tngtech.archunit.library.dependencies.SlicesRuleDefinition.slices;
import static com.tngtech.archunit.library.freeze.FreezingArchRule.freeze;

// Rules wrapped in freeze(...) tolerate today's violations and fail only on new ones.
@AnalyzeClasses(packages = "com.example", importOptions = ImportOption.DoNotIncludeTests.class)
class ArchitectureTest {

    @ArchTest
    static final ArchRule no_field_injection = freeze(
        noFields().should().beAnnotatedWith(Autowired.class)
            .because("constructor injection keeps dependencies explicit and testable"));

    @ArchTest
    static final ArchRule no_package_cycles = freeze(
        slices().matching("com.example.(*)..").should().beFreeOfCycles()
            .because("cycles make changes ripple unpredictably"));

    @ArchTest
    static final ArchRule layers = freeze(
        layeredArchitecture().consideringOnlyDependenciesInLayers()
            .layer("Web").definedBy("..web..", "..controller..")
            .layer("Service").definedBy("..service..", "..application..")
            .layer("Persistence").definedBy("..repository..", "..persistence..")
            .whereLayer("Web").mayNotBeAccessedByAnyLayer()
            .whereLayer("Service").mayOnlyBeAccessedByLayers("Web")
            .whereLayer("Persistence").mayOnlyBeAccessedByLayers("Service")
            .because("controllers delegate; services own use cases and transactions"));

    @ArchTest
    static final ArchRule controllers_do_not_expose_entities = freeze(
        noClasses().that().areAnnotatedWith(RestController.class)
            .should().dependOnClassesThat().areAnnotatedWith(Entity.class)
            .because("API contracts must not be coupled to the database schema"));

    @ArchTest
    static final ArchRule transactions_only_in_service_layer = freeze(
        noMethods().that().areDeclaredInClassesThat().resideOutsideOfPackages("..service..", "..application..")
            .should().beAnnotatedWith(Transactional.class)
            .because("transaction boundaries belong to use cases"));

    @ArchTest
    static final ArchRule no_lombok_data_on_entities = freeze(
        noClasses().that().areAnnotatedWith(Entity.class)
            .should().beAnnotatedWith("lombok.Data")
            .because("generated equals/hashCode/toString break JPA identity and lazy loading"));
}
