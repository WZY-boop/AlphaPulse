package com.alphapulse.service;

import com.alphapulse.domain.strategy.Strategy;
import com.alphapulse.domain.strategy.StrategyRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.*;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class StrategyServiceTest {

    @Mock
    private StrategyRepository strategyRepository;

    @InjectMocks
    private StrategyService strategyService;

    private Strategy testStrategy;

    @BeforeEach
    void setUp() {
        testStrategy = new Strategy();
        testStrategy.setId(1L);
        testStrategy.setUserId(1L);
        testStrategy.setName("Test Strategy");
        Map<String, Object> params = new HashMap<>();
        params.put("fast", 5);
        params.put("slow", 10);
        testStrategy.setParametersJson(params);
    }

    @Test
    void testCreateStrategy() {
        // Given
        Long userId = 1L;
        String name = "Test Strategy";
        Map<String, Object> parameters = new HashMap<>();
        parameters.put("fast", 5);
        parameters.put("slow", 10);
        when(strategyRepository.save(any(Strategy.class))).thenReturn(testStrategy);

        // When
        Strategy result = strategyService.createStrategy(userId, name, parameters);

        // Then
        assertNotNull(result);
        assertEquals(userId, result.getUserId());
        assertEquals(name, result.getName());
        verify(strategyRepository, times(1)).save(any(Strategy.class));
    }

    @Test
    void testFindById() {
        // Given
        Long id = 1L;
        when(strategyRepository.findById(id)).thenReturn(Optional.of(testStrategy));

        // When
        Optional<Strategy> result = strategyService.findById(id);

        // Then
        assertTrue(result.isPresent());
        assertEquals(testStrategy.getId(), result.get().getId());
        verify(strategyRepository, times(1)).findById(id);
    }

    @Test
    void testFindByIdNotFound() {
        // Given
        Long id = 999L;
        when(strategyRepository.findById(id)).thenReturn(Optional.empty());

        // When
        Optional<Strategy> result = strategyService.findById(id);

        // Then
        assertTrue(result.isEmpty());
        verify(strategyRepository, times(1)).findById(id);
    }

    @Test
    void testFindByUserId() {
        // Given
        Long userId = 1L;
        List<Strategy> strategies = Arrays.asList(testStrategy);
        when(strategyRepository.findByUserId(userId)).thenReturn(strategies);

        // When
        List<Strategy> result = strategyService.findByUserId(userId);

        // Then
        assertNotNull(result);
        assertEquals(1, result.size());
        assertEquals(testStrategy.getId(), result.get(0).getId());
        verify(strategyRepository, times(1)).findByUserId(userId);
    }

    @Test
    void testUpdateStrategy() {
        // Given
        Long id = 1L;
        String newName = "Updated Strategy";
        Map<String, Object> newParams = new HashMap<>();
        newParams.put("fast", 10);
        newParams.put("slow", 20);
        when(strategyRepository.findById(id)).thenReturn(Optional.of(testStrategy));
        when(strategyRepository.save(any(Strategy.class))).thenAnswer(invocation -> {
            Strategy strategy = invocation.getArgument(0);
            return strategy;
        });

        // When
        Strategy result = strategyService.updateStrategy(id, newName, newParams);

        // Then
        assertNotNull(result);
        assertEquals(newName, result.getName());
        assertEquals(newParams, result.getParametersJson());
        verify(strategyRepository, times(1)).findById(id);
        verify(strategyRepository, times(1)).save(any(Strategy.class));
    }

    @Test
    void testUpdateStrategyOnlyName() {
        // Given
        Long id = 1L;
        String newName = "Updated Strategy";
        when(strategyRepository.findById(id)).thenReturn(Optional.of(testStrategy));
        when(strategyRepository.save(any(Strategy.class))).thenAnswer(invocation -> {
            Strategy strategy = invocation.getArgument(0);
            return strategy;
        });

        // When
        Strategy result = strategyService.updateStrategy(id, newName, null);

        // Then
        assertNotNull(result);
        assertEquals(newName, result.getName());
        verify(strategyRepository, times(1)).findById(id);
        verify(strategyRepository, times(1)).save(any(Strategy.class));
    }

    @Test
    void testUpdateStrategyOnlyParameters() {
        // Given
        Long id = 1L;
        Map<String, Object> newParams = new HashMap<>();
        newParams.put("fast", 10);
        when(strategyRepository.findById(id)).thenReturn(Optional.of(testStrategy));
        when(strategyRepository.save(any(Strategy.class))).thenAnswer(invocation -> {
            Strategy strategy = invocation.getArgument(0);
            return strategy;
        });

        // When
        Strategy result = strategyService.updateStrategy(id, null, newParams);

        // Then
        assertNotNull(result);
        assertEquals(newParams, result.getParametersJson());
        verify(strategyRepository, times(1)).findById(id);
        verify(strategyRepository, times(1)).save(any(Strategy.class));
    }

    @Test
    void testUpdateStrategyNotFound() {
        // Given
        Long id = 999L;
        String newName = "Updated Strategy";
        when(strategyRepository.findById(id)).thenReturn(Optional.empty());

        // When & Then
        assertThrows(RuntimeException.class, () -> strategyService.updateStrategy(id, newName, null));
        verify(strategyRepository, times(1)).findById(id);
        verify(strategyRepository, never()).save(any(Strategy.class));
    }

    @Test
    void testDeleteStrategy() {
        // Given
        Long id = 1L;
        when(strategyRepository.existsById(id)).thenReturn(true);
        doNothing().when(strategyRepository).deleteById(id);

        // When
        strategyService.deleteStrategy(id);

        // Then
        verify(strategyRepository, times(1)).existsById(id);
        verify(strategyRepository, times(1)).deleteById(id);
    }
}
